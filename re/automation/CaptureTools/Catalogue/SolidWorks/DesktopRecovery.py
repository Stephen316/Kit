# SPDX-License-Identifier: MIT
from hashlib import sha256
import json
import re
from pathlib import Path
from secrets import token_hex

from CaptureTools.Catalogue.SolidWorks.SolidRecovery import RPC_LOST, SolidRecovery
from Records import read_record
from Sessions import write_private


BLOCKED_RETRIES=6


class DesktopPhaseFailure(SolidRecovery):
    def __init__(self, folder, life):
        self.folder=folder
        self.life=life
        super().__init__(RPC_LOST,f"catalogue {life['phase']} native infrastructure failed; inspect {folder}")


class DesktopGroupFailure(RuntimeError):
    pass


class DesktopGroup:
    def __init__(self, session, group, retained_count):
        self.session=session
        self.path,self.rows=group
        self.retained_count=retained_count
        self.attempts={"first":0,"second":0}
        self.blocked={"first":[],"second":[]}
        self.sources={self.path:sha256(self.path.read_bytes()).hexdigest()}
        self.directories=[]
        root=session.root.resolve(strict=True)
        self.root=root
        for row in self.rows:
            output=Path(row['output'])
            configuration=Path(row['configuration'])
            recipe=read_record(configuration)['recipe']
            directory=output/recipe
            if (output.is_symlink() or output.is_junction() or output.resolve(strict=True).parent!=root
                or configuration.is_symlink() or configuration.resolve(strict=True).parent!=output.resolve()
                or directory.parent!=output or directory.resolve().parent!=output.resolve()):
                raise ValueError('catalogue recovery paths escape their owned case')
            self.sources[configuration]=sha256(configuration.read_bytes()).hexdigest()
            self.directories.append((output,directory))
        self.baselines={}
        self.witnesses={}
        self.failures=[]

    def check_sources(self):
        for output,directory in self.directories:
            if output.is_symlink() or output.is_junction() or output.resolve(strict=True).parent!=self.root:
                raise ValueError('catalogue recovery case directory changed ownership')
        for path,pin in self.sources.items():
            if path.is_symlink() or sha256(path.read_bytes()).hexdigest()!=pin:
                raise ValueError('catalogue recovery source changed')

    def check_witnesses(self):
        for path,(size,digest) in self.witnesses.items():
            parent=path.parent
            if (parent.is_symlink() or parent.is_junction() or not parent.is_dir()
                or parent.resolve(strict=True)!=parent or path.is_symlink() or path.is_junction()
                or not path.is_file() or path.resolve(strict=True)!=path
                or path.stat().st_size!=size or sha256(path.read_bytes()).hexdigest()!=digest):
                raise ValueError('catalogue first-phase curve witness changed')

    def capture_pins(self):
        pins={}
        witnesses={}
        for output,directory in self.directories:
            recipe=directory.name
            record=directory/'first.json'
            if record.is_symlink():
                raise ValueError('catalogue first-phase evidence is linked')
            first_bytes=record.read_bytes()
            pins[record]=sha256(first_bytes).hexdigest()
            for path in (directory/(recipe+'-solidworks-baseline-a.SLDPRT'),
                         output/'first-owner.json',output/'first-native.json'):
                if path.is_symlink():
                    raise ValueError('catalogue first-phase evidence is linked')
                pins[path]=sha256(path.read_bytes()).hexdigest()
            if b'"curve_segment_snapshot"' in first_bytes:
                try:
                    save=json.loads(first_bytes)['observations']['baseline']['curve_segment_snapshot']['save']
                    name=save['file']
                    size=save['size_bytes']
                    digest=save['sha256']
                except (KeyError,TypeError,ValueError) as error:
                    raise ValueError('invalid first-phase curve witness in '+str(record)) from error
                if (not isinstance(name,str) or not re.fullmatch(r'[0-9a-f]{16}\.SLDPRT',name)
                    or type(size) is not int or size<=0
                    or not isinstance(digest,str)):
                    raise ValueError('catalogue first-phase curve witness identity differs')
                path=directory/'curve-witnesses'/name
                witnesses[path]=(size,digest)
                pins[path]=digest
            timing=output/'first-timings.json'
            if timing.exists():
                pins[timing]=sha256(timing.read_bytes()).hexdigest()
            first=read_record(output/'first-native.json')
            for item in first['retained_documents']:
                path=Path(item['path'])
                if path.is_symlink() or sha256(path.read_bytes()).hexdigest()!=item['sha256']:
                    raise ValueError('catalogue first-phase retained bytes changed')
                if not any(path.is_relative_to(folder) for _,folder in self.directories):
                    self.sources[path]=item['sha256']
                else:
                    pins[path]=item['sha256']
        self.witnesses=witnesses
        self.check_witnesses()
        self.baselines=pins

    def archive(self,phase):
        self.check_sources()
        if phase=='second':
            self.check_witnesses()
        archive=self.session.root/('f-'+token_hex(4))
        archive.mkdir()
        moved=[]
        for index,(output,directory) in enumerate(self.directories):
            candidates=[]
            if directory.exists():
                if directory.is_symlink() or directory.is_junction() or directory.resolve().parent!=output.resolve():
                    raise ValueError('catalogue recovery recipe directory changed ownership')
                if phase=='first':
                    candidates=[directory]
                else:
                    for path in directory.iterdir():
                        if path in self.baselines:
                            continue
                        if any(witness.parent==path for witness in self.witnesses):
                            if path.is_symlink() or path.is_junction() or not path.is_dir():
                                raise ValueError('catalogue recovery witness directory changed ownership')
                            candidates.extend(child for child in path.iterdir() if child not in self.baselines)
                        else:
                            candidates.append(path)
            candidates.extend(output/(stage+suffix) for stage in (('first','second') if phase=='first' else ('second',))
                              for suffix in ('-owner.json','-native.json','-timings.json'))
            target=archive/str(index)
            target.mkdir()
            for path in candidates:
                if not path.exists():
                    continue
                if path.is_symlink() or path.is_junction() or (path.is_dir() and any(child.is_symlink() or child.is_junction() for child in path.rglob('*'))):
                    raise ValueError('catalogue recovery refuses linked artifacts')
                destination=target/path.name
                if path.parent.name=='curve-witnesses':
                    destination=target/'curve-witnesses'/path.name
                    destination.parent.mkdir(exist_ok=True)
                path.rename(destination)
                moved.append({'from':str(path),'to':str(destination)})
        write_private(archive/'Recovery.json',{'manifest':str(self.path),'phase':phase,'attempts':self.attempts,
            'sources':{str(path):pin for path,pin in self.sources.items()},'moved':moved,'failures':self.failures,
            'blocked_by_hung_owned':self.blocked})

    def run(self,phase):
        while True:
            self.check_sources()
            if phase=='second':
                self.check_witnesses()
            if phase=='second' and (not self.baselines or any(not path.exists() or path.is_symlink()
                or sha256(path.read_bytes()).hexdigest()!=pin for path,pin in self.baselines.items())):
                raise ValueError('catalogue verifier inputs changed before owned launch')
            if self.attempts[phase]>=3:
                raise DesktopGroupFailure(f'catalogue group {phase} exhausted three owned attempts; inspect {self.path}')
            self.attempts[phase]+=1
            try:
                folder=self.session.phase(self.path,phase,self.retained_count(self.rows,phase))
            except DesktopPhaseFailure as error:
                if error.life.get('exit_observed') is not True:
                    raise ValueError('catalogue retry requires confirmed owned process exit') from error
                if error.life.get('retry_kind')=='blocked_by_hung_owned' and len(self.blocked[phase])<BLOCKED_RETRIES:
                    self.attempts[phase]-=1
                    self.blocked[phase].append({'folder':str(error.folder),'blockers':error.life['blocked_by_hung_owned'],
                        'lifetime_sha256':sha256((error.folder/'Lifetime.json').read_bytes()).hexdigest()})
                    self.check_sources()
                    self.archive('first' if phase=='first' else 'second')
                    continue
                self.failures.append({'phase':phase,'attempt':self.attempts[phase],'folder':str(error.folder),
                    'lifetime_sha256':sha256((error.folder/'Lifetime.json').read_bytes()).hexdigest()})
                self.check_sources()
                changed=phase=='second' and any(not path.exists() or path.is_symlink()
                    or sha256(path.read_bytes()).hexdigest()!=pin for path,pin in self.baselines.items())
                if self.attempts[phase]>=3:
                    write_private(self.path.with_suffix('.Recovery.json'),{'status':'exhausted','phase':phase,
                        'attempts':self.attempts,'failures':self.failures,'blocked_by_hung_owned':self.blocked})
                    raise DesktopGroupFailure(f'catalogue group {phase} exhausted three owned attempts; inspect {error.folder}') from error
                self.archive('first' if phase=='first' or changed else 'second')
                if changed:
                    self.baselines={}
                    self.witnesses={}
                    self.run('first')
                continue
            self.check_sources()
            for output,_ in self.directories:
                for suffix in ('-owner.json','-native.json'):
                    destination=output/(phase+suffix)
                    with destination.open('xb') as receipt:
                        receipt.write((folder/(phase+suffix)).read_bytes())
            if phase=='first':
                self.capture_pins()
            else:
                self.check_witnesses()
            if phase=='second' and any(not path.exists() or path.is_symlink() or sha256(path.read_bytes()).hexdigest()!=pin
                     for path,pin in self.baselines.items()):
                raise ValueError('catalogue successful verifier changed its first-phase evidence')
            write_private(self.path.with_suffix('.Recovery.json'),{'status':phase+'-completed','attempts':self.attempts,
                'failures':self.failures,'blocked_by_hung_owned':self.blocked,'source_sha256':{str(path):pin for path,pin in self.sources.items()},
                'baseline_sha256':{str(path):pin for path,pin in self.baselines.items()}})
            return folder


def RunDesktopGroup(session,group,retained_count):
    recovery=DesktopGroup(session,group,retained_count)
    recovery.run('first')
    return recovery.run('second')
