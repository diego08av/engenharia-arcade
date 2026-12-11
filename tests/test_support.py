import atexit
import os
from pathlib import Path
import tempfile

_sessao = tempfile.TemporaryDirectory(prefix='arcade_tests_')
atexit.register(_sessao.cleanup)
os.environ['ARCADE_ACHIEVEMENTS_PATH'] = str(Path(_sessao.name) / 'conquistas.json')
