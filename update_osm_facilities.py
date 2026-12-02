"""Run from the project root after copying this patch into it."""
import ast
import os
from pathlib import Path
import shutil
import sqlite3
import sys
import tempfile
from datetime import datetime

ROOT = Path(__file__).resolve().parent
os.chdir(ROOT)
sys.path.insert(0, str(ROOT))
sys.pycache_prefix = tempfile.mkdtemp(prefix='hk_facility_update_')
seed_path = ROOT / 'app' / 'seed_data.py'
score_path = ROOT / 'app' / 'scoring.py'
if not seed_path.exists() or not score_path.exists():
    raise RuntimeError('Put this script beside main.py in your existing project first.')
seed = seed_path.read_text(encoding='utf-8-sig')
score = score_path.read_text(encoding='utf-8-sig')
node = next((n for n in ast.parse(seed).body if isinstance(n, ast.FunctionDef) and n.name=='seed_facilities'), None)
if node is None:
    raise RuntimeError('Cannot locate seed_facilities; no source files changed.')
old = 'facilities = self.db.query(Facility).filter(Facility.district_id == shop.district_id).all()'
new = '''# OSM facilities: bounding box first, exact radius in each scoring method.
        lat_radius = 1000 / 110_000
        lon_radius = lat_radius / max(math.cos(math.radians(shop.latitude)), 0.01)
        facilities = self.db.query(Facility).filter(
            Facility.latitude.between(shop.latitude - lat_radius, shop.latitude + lat_radius),
            Facility.longitude.between(shop.longitude - lon_radius, shop.longitude + lon_radius),
        ).all()'''
if old in score:
    updated_score = score.replace(old, new, 1)
elif '# OSM facilities: bounding box first' in score:
    updated_score = score
else:
    raise RuntimeError('Facility query differs from expected version; no source files changed.')
lines = seed.splitlines(keepends=True)
replacement = '''def seed_facilities(db: Session):
    """Preserve MTR/market records; load real OSM facilities, never generate mocks."""
    from app.osm_facilities import seed_osm_facilities
    seed_osm_facilities(db)

'''
updated_seed = ''.join(lines[:node.lineno-1]) + replacement + ''.join(lines[node.end_lineno:])
ast.parse(updated_seed); ast.parse(updated_score)
backup = ROOT / 'backups' / ('osm_facilities_' + datetime.now().strftime('%Y%m%d_%H%M%S_%f'))
backup.mkdir(parents=True)
shutil.copy2(seed_path, backup / 'seed_data.py')
shutil.copy2(score_path, backup / 'scoring.py')
from app.database import engine, SessionLocal
if engine.url.get_backend_name() != 'sqlite':
    raise RuntimeError('This updater requires SQLite; no source files changed.')
database = Path(engine.url.database).resolve()
if not database.exists():
    raise RuntimeError('Existing database missing; no source files changed.')
with sqlite3.connect(str(database)) as original, sqlite3.connect(str(backup / 'hk_locator.db')) as copied:
    original.backup(copied)
from app.osm_facilities import seed_osm_facilities
with SessionLocal() as db:
    seed_osm_facilities(db)
seed_path.write_text(updated_seed, encoding='utf-8')
score_path.write_text(updated_score, encoding='utf-8')
from sqlalchemy import text
with engine.connect() as connection:
    for row in connection.execute(text('SELECT facility_type, COUNT(*) FROM facilities GROUP BY facility_type')):
        print(row[0], row[1])
print('Update complete. Restart your server and run scoring again.')
print('Backup:', backup)
