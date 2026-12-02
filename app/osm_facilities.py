"""Import the supplied deduplicated OSM facility snapshot."""
import hashlib
import json
from pathlib import Path
from sqlalchemy import text
from app.models import Facility, District

TYPES = ('bus_stop', 'school', 'office_building', 'shopping_mall', 'residential')

def seed_osm_facilities(db):
    path = Path(__file__).resolve().parents[1] / 'data' / 'osm_facilities.json'
    content = path.read_bytes()
    digest = hashlib.sha256(content).hexdigest()
    rows = json.loads(content)
    if not rows or any(row['facility_type'] not in TYPES for row in rows):
        raise ValueError('Invalid facility snapshot')
    districts = db.query(District).all()
    if not districts:
        raise ValueError('District data must be initialized first')
    db.execute(text('CREATE TABLE IF NOT EXISTS osm_facility_import_state (source TEXT PRIMARY KEY, digest TEXT NOT NULL)'))
    previous = db.execute(text('SELECT digest FROM osm_facility_import_state WHERE source=:source'), {'source':'osm_facilities'}).scalar()
    actual = db.query(Facility).filter(Facility.facility_type.in_(TYPES)).count()
    if previous == digest and actual == len(rows):
        db.commit()
        return
    # Administrative IDs are approximate nearest-centre labels, not boundary joins.
    # Distance scoring searches coordinates across district boundaries.
    import math
    prepared = []
    for row in rows:
        lat, lon = row['latitude'], row['longitude']
        if not (math.isfinite(lat) and math.isfinite(lon) and -90 <= lat <= 90 and -180 <= lon <= 180):
            raise ValueError('Invalid coordinates')
        nearest = min(districts, key=lambda d: (d.latitude-lat)**2 + ((d.longitude-lon)*math.cos(math.radians(lat)))**2)
        prepared.append({'name':row['name'], 'district_id':nearest.id, 'latitude':lat, 'longitude':lon, 'facility_type':row['facility_type']})
    try:
        db.query(Facility).filter(Facility.facility_type.in_(TYPES)).delete(synchronize_session=False)
        for start in range(0, len(prepared), 2000):
            db.bulk_insert_mappings(Facility, prepared[start:start+2000])
        db.execute(text('DELETE FROM osm_facility_import_state WHERE source=:source'), {'source':'osm_facilities'})
        db.execute(text('INSERT INTO osm_facility_import_state(source,digest) VALUES (:source,:digest)'), {'source':'osm_facilities','digest':digest})
        db.commit()
    except Exception:
        db.rollback()
        raise
