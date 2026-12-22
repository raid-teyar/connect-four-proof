"""For the planted-bug scripts: make a disposable copy of the project under out/ (git-ignored) and
move into it, so that a script mutates only the copy and never the rules or any file of the
checkout."""
import os, shutil

def enter(name):
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    copy = os.path.join(root, "out", "planted-" + name)
    if os.path.isdir(copy):
        shutil.rmtree(copy)
    skip = shutil.ignore_patterns(".git", "bazel-*", "out")
    shutil.copytree(root, copy, ignore=skip, symlinks=True)
    # The module file points at the Rattle checkout beside the project; from the copy that path is
    # one level wrong, so it names the checkout by its full path (the copy is never committed).
    module = os.path.join(copy, "MODULE.bazel")
    text = open(module).read()
    old = 'path = "../rattle/rattle"'
    assert text.count(old) == 1, "MODULE.bazel does not point at ../rattle/rattle"
    rattle = os.path.join(os.path.dirname(root), "rattle", "rattle")
    open(module, "w").write(text.replace(old, 'path = "%s"' % rattle))
    os.chdir(copy)
