from pathlib import Path


# a separate forge shaped process records real notification routes and persistent retry state
def NoticeFixture(WorkPath: Path) -> None:
    Client = WorkPath / "gh"
    _ = Client.write_text(
        "\n".join(
            (
                "#!/usr/bin/env python3",
                "import json,pathlib,sys",
                "root=pathlib.Path(__file__).parent",
                "config=json.loads((root/'.agents/skills/standard-pr-practice/ReviewBot.json').read_text())",
                "state_path=root/'Forge.json'",
                "state=json.loads(state_path.read_text()) if state_path.exists() else {'comments':[],'routes':[]}",
                "route=sys.argv[2]",
                "state['routes'].append(route)",
                "if '--input' in sys.argv:",
                " payload=json.load(sys.stdin)",
                " if '/comments' in route:",
                "  result={'user':{'id':config['Reviewers'][0]['UserId']},'body':payload['body']}",
                "  state['comments'].append(result)",
                " else:",
                "  result={'app':{'id':config['AccountReview']['AppId']}}",
                "elif '/comments' in route:",
                " result=state['comments']",
                "else:",
                " result={'head':{'sha':'1'*40}}",
                "state_path.write_text(json.dumps(state))",
                "print(json.dumps(result))",
            )
        )
        + "\n"
    )
    Client.chmod(0o700)
