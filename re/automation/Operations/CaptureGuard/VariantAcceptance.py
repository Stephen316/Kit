import hashlib
import json


class VariantAcceptance:
    def __init__(self, record=None):
        self.record = record or dict(schema_version=1, observations={}, exclusions={}, canaries=[])

    def observe(self, report):
        for case in report['cases']:
            if case.get('verification_mode', 'fresh_process') != 'fresh_process':
                continue
            identity = hashlib.sha256(json.dumps(case['case'], sort_keys=True, separators=(',', ':')).encode()).hexdigest()
            key = report['source'] + ':' + identity
            observation = dict(source=report['source'], variant=case['case']['recipe'], rejected='native_rejection' in case, reason=case.get('native_rejection'), report=report['report'], job=report['job'])
            previous = self.record['observations'].get(key)
            if previous is not None:
                continue
            self.record['observations'][key] = observation
        for variant, counts in self.table(report['source']).items():
            if counts['observed'] >= 3 and counts['rejected'] * 2 > counts['observed']:
                self.record['exclusions'].setdefault(variant, dict(reason='at least three distinct cases and majority natively rejected', counts=counts, report=report['report'], source=report['source']))
                for receipt in self.record['canaries']:
                    if receipt['source'] == report['source'] and variant in receipt['variants']:
                        newer = [row for key, row in self.record['observations'].items() if key not in receipt.get('observations', []) and row['source'] == report['source'] and row['variant'] == variant]
                        if len(newer) >= 3 and sum(row['rejected'] for row in newer) * 2 > len(newer):
                            receipt.update(accepted=False, revoked_by=report['report'])

    def table(self, source=None):
        table = {}
        for row in self.record['observations'].values():
            if source is not None and row['source'] != source:
                continue
            counts = table.setdefault(row['variant'], dict(observed=0, accepted=0, rejected=0))
            counts['observed'] += 1
            counts['rejected' if row['rejected'] else 'accepted'] += 1
        return table

    def eligible(self, variant, source):
        exclusion = self.record['exclusions'].get(variant)
        if exclusion is None:
            counts = self.table(source).get(variant, {})
            return counts.get('accepted', 0) >= 3 and counts.get('accepted', 0) > counts.get('rejected', 0)
        return any(row['accepted'] and row['source'] == source and variant in row['variants'] for row in self.record['canaries'])

    def canary(self, source, variants, reports, evidence):
        selected = [row for row in reports if row['case']['recipe'] in variants]
        distinct = {variant: {json.dumps(row['case'], sort_keys=True, separators=(',', ':')) for row in selected if row['case']['recipe'] == variant} for variant in variants}
        accepted = bool(variants) and all(len(distinct[variant]) >= 3 for variant in variants) and all('native_rejection' not in row and row.get('verification_mode', 'fresh_process') == 'fresh_process' for row in reports)
        receipt = dict(source=source, variants=variants, accepted=accepted, evidence=evidence, cases=len(selected), observations=list(self.record['observations']))
        self.record['canaries'].append(receipt)
        return receipt
