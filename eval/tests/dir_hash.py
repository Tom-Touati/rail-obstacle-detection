"""Directory hash of the segmentation caches the CPU tests read (audit pass 102 NA2).
Hash of a folder = sha256 of the text made of one line '<sha256 of file> <path relative to the folder, />' per file,
sorted by path, every file under the folder (recursive).
    python eval/tests/dir_hash.py <dir> [...]   -> '<hash> <n files> <dir>' per folder"""
import hashlib, os, sys


def dir_hash(d):
    lines = []
    for root, _, files in os.walk(d):
        for f in files:
            p = os.path.join(root, f)
            lines.append(hashlib.sha256(open(p, 'rb').read()).hexdigest() + ' ' + os.path.relpath(p, d).replace(os.sep, '/'))
    lines.sort(key=lambda l: l.split(' ', 1)[1])
    return hashlib.sha256('\n'.join(lines).encode()).hexdigest(), len(lines)


if __name__ == '__main__':
    for d in sys.argv[1:]:
        h, n = dir_hash(d)
        print(f'{h} {n} {d.replace(os.sep, "/")}', flush=True)
