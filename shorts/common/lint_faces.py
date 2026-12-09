# -*- coding: utf-8 -*-
"""lint_faces.py - у героев и животных ГЛАДКИЕ лица: ни глаз, ни носа, ни рта, ни бровей, ресниц, зрачков.
Линтер читает исходники (AST) и ищет в ИМЕНАХ (функции, классы, переменные, аргументы, атрибуты, ключи/имена деталей в
строках-идентификаторах) запретные слова-признаки лица. Комментарии и докстринги, где написано «нет глаз», не считаются.

Запуск:   python3 shorts/common/lint_faces.py [путь ...]        (по умолчанию - вся папка shorts/, кроме _source и .cache)
Из кода:  from shorts.common import lint_faces;  ok, problems = lint_faces.run()
Код возврата: 0 - чисто, 1 - найдены запретные имена.

Запретные слова (целиком, после разбиения snake_case/camelCase на части): eye, eyes, eyebrow, eyelash, brow, nose, nostril,
mouth, lip, lips, pupil, lash, lashes, tongue, teeth, tooth, iris, smile, grin, глаз*, нос, рот, бров*, ресниц*, зрач*, улыбк*.
Если слово нужно по делу (например, 'iris' как название кольцевого перехода) - назовите по-другому: 'hole', 'ring'.
Маркеры в комментариях вида `# FACE:` (кто-то пометил, что рисует лицо) - тоже ошибка.
"""
import ast
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)          # .../shorts
BAD = {'eye', 'eyes', 'eyebrow', 'eyebrows', 'eyelash', 'eyelashes', 'brow', 'brows', 'nose', 'nostril', 'nostrils', 'mouth',
       'lip', 'lips', 'pupil', 'pupils', 'lash', 'lashes', 'tongue', 'teeth', 'tooth', 'iris', 'smile', 'grin', 'smirk', 'frown'}
BAD_RU = re.compile(r'(глаз|нос[аеуыо]?$|^рот|бров|ресниц|зрач|улыбк|ухмыл)', re.I)
SKIP_DIRS = {'_source', '.cache', '__pycache__', 'fonts', '.git'}
SKIP_FILES = {'lint_faces.py'}     # в нём самом лежит список запретных слов


def _tokens(name):
    s = re.sub(r'([a-z0-9])([A-Z])', r'\1_\2', name)
    return [t.lower() for t in re.split(r'[_\W]+', s) if t]


def _bad_name(name):
    for t in _tokens(name):
        if t in BAD or BAD_RU.search(t):
            return t
    return None


def check_source(src, path='<src>'):
    problems = []
    try:
        tree = ast.parse(src)
    except SyntaxError as e:
        return [(path, e.lineno or 0, 'синтаксическая ошибка: %s' % e.msg)]
    doc_nodes = set()
    for node in ast.walk(tree):
        if isinstance(node, (ast.Module, ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) and node.body:
            b = node.body[0]
            if isinstance(b, ast.Expr) and isinstance(getattr(b, 'value', None), ast.Constant) and isinstance(b.value.value, str):
                doc_nodes.add(id(b.value))
    for node in ast.walk(tree):
        names = []
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            names.append(node.name)
            if hasattr(node, 'args'):
                a = node.args
                names += [x.arg for x in a.args + a.kwonlyargs + a.posonlyargs]
        elif isinstance(node, ast.Name):
            names.append(node.id)
        elif isinstance(node, ast.Attribute):
            names.append(node.attr)
        elif isinstance(node, ast.keyword) and node.arg:
            names.append(node.arg)
        elif isinstance(node, ast.alias):
            names.append((node.asname or node.name).split('.')[-1])
        elif isinstance(node, ast.Constant) and isinstance(node.value, str) and id(node) not in doc_nodes:
            v = node.value
            if len(v) <= 40 and re.fullmatch(r'[A-Za-z_][A-Za-z0-9_:\-]*', v):      # строка-идентификатор: имя детали/позы/реквизита
                names.append(v)
        for nm in names:
            bad = _bad_name(nm)
            if bad:
                problems.append((path, getattr(node, 'lineno', 0), 'запретное имя %r (признак лица: %s)' % (nm, bad)))
    for i, line in enumerate(src.splitlines(), 1):
        if re.search(r'#\s*FACE\s*:', line):
            problems.append((path, i, 'маркер «# FACE:» - лица рисовать нельзя'))
    return problems


def iter_files(paths):
    for p in paths:
        if os.path.isfile(p):
            if os.path.basename(p) not in SKIP_FILES:
                yield p
            continue
        for d, dirs, files in os.walk(p):
            dirs[:] = [x for x in dirs if x not in SKIP_DIRS]
            for f in files:
                if f.endswith('.py') and f not in SKIP_FILES:
                    yield os.path.join(d, f)


def run(paths=None, quiet=False):
    paths = paths or [ROOT]
    problems, nfiles = [], 0
    for f in iter_files(paths):
        nfiles += 1
        problems += check_source(open(f, encoding='utf-8').read(), f)
    if not quiet:
        for p, ln, msg in problems:
            print('%s:%d: %s' % (os.path.relpath(p), ln, msg))
        print('lint_faces: файлов %d, %s' % (nfiles, 'ЧИСТО - лица гладкие' if not problems else 'ОШИБОК: %d' % len(problems)))
    return (not problems), problems


if __name__ == '__main__':
    ok, _ = run(sys.argv[1:] or None)
    sys.exit(0 if ok else 1)
