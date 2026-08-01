import glob
import os
import re

os.chdir(os.path.dirname(os.path.abspath(__file__)))

reqs = set()
for f in ["requirements.txt"]:
    for line in open(f, encoding="utf-8"):
        line = line.strip()
        if (line and not line.startswith("#") and "==" in line) or (line and not line.startswith("#")):
            reqs.add(re.split(r"[<>=!~\[\]]", line)[0].strip())

top = set()
for f in glob.glob("app/**/*.py", recursive=True):
    src = open(f, encoding="utf-8").read()
    for m in re.finditer(r"^\s*(?:import|from)\s+([a-zA-Z_][a-zA-Z0-9_]*)", src, re.M):
        top.add(m.group(1))

stdlib = set(__import__("sys").stdlib_module_names)
third_party = sorted(t for t in top if t not in stdlib and t != "app" and not t.startswith("app"))

def pkg(name):
    aliases = {
        "cv2": "opencv-python", "yaml": "pyyaml", "PIL": "pillow", "dateutil": "python-dateutil",
        "jose": "python-jose", "jwt": "pyjwt", "dotenv": "python-dotenv", "bson": "pymongo",
        "google": "google-cloud-storage", "kubernetes": "kubernetes", "grpc": "grpcio",
    }
    return aliases.get(name, name)

print("THIRD-PARTY IMPORTS:")
for t in third_party:
    print(" ", t, "->", pkg(t))
print("\nMANIFEST (requirements.txt):")
for r in sorted(reqs):
    print(" ", r)
