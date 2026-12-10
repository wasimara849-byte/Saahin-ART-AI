import glob, os

for fp in sorted(glob.glob("app/src/main/java/com/wasim/saahinai/*.kt")):
    with open(fp, "r", encoding="utf-8") as f:
        c = f.read()
    print(f"{os.path.basename(fp)}: lines={len(c.splitlines())}, {{={c.count('{')}, }}={c.count('}')}")

print("\n=== MainActivity.kt lines 615 to end ===")
with open("app/src/main/java/com/wasim/saahinai/MainActivity.kt", "r", encoding="utf-8") as f:
    lines = f.readlines()
for i in range(max(0, 614), len(lines)):
    print(f"{i+1}: {lines[i]}", end="")
