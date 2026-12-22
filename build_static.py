"""Export the first 100 seed pairs as a standalone browser simulation."""
import base64
from copy import deepcopy
import gzip
import json
from pathlib import Path
import sys

from models import NetConfigAction
from server.environment import NetConfigEnvironment

def build():
    # Intern identical observations, including the outcome for each submitted plan.
    entries, records = {}, []
    actions = [NetConfigAction(plan=i) for i in range(9)]

    def tree(env, obs):
        record = obs.model_dump_json(exclude={"rules", "metadata"})
        if record not in entries:
            entries[record] = len(records)
            records.append(json.loads(record))
        index = entries[record]
        if obs.done:
            return index
        children = []
        for action in actions:
            branch = deepcopy(env)
            children.append(tree(branch, branch.step(action)))
        return [index, *children]

    roots = []
    for seed in range(100):
        for variant in (0, 1):
            env = NetConfigEnvironment()
            roots.append(tree(env, env.reset(seed=seed, variant=variant)))
    raw = json.dumps([records, roots], separators=(",", ":")).encode()
    return base64.b64encode(gzip.compress(raw, mtime=0)).decode()


if __name__ == "__main__":
    page = Path("server/index.html").read_text(encoding="utf8")
    start = page.index("let r=await fetch")
    end = page.index("game=next;", start)
    page = page[:start] + """const [records,roots]=await archive;
 let node=roots[next.seed*2+next.variant];
 for(const p of next.plans)node=node[p+1];
 let o=records[Array.isArray(node)?node[0]:node];
 """ + page[end:]
    start = page.index('<p>POST a seed')
    end = page.index('<pre id="code">', start)
    page = page[:start] + """<p>This demo replays every possible move for seeds 0–99 from the Python simulator. To run your own policy, clone the GitHub project and start the local server. Send this position to it:</p>""" + page[end:]
    page = page.replace("location.origin", "'http://127.0.0.1:7860'")
    page = page.replace("2147483647", "99").replace("Math.random()*100000", "Math.random()*100")
    decoder = """const archive=new Response(new Blob([Uint8Array.from(atob('DATA'),c=>c.charCodeAt(0))]).stream().pipeThrough(new DecompressionStream('gzip'))).json();"""
    page = page.replace("<script>", "<script>\\n".replace("\\n", "\n") + decoder.replace("DATA", build()))
    from server.incidents import dashboard
    output = Path(sys.argv[1])
    output.with_name("vlan.html").write_text(page, encoding="utf8")
    output.write_text(dashboard(), encoding="utf8")
