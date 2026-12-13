import os
import sqlite3
from contextlib import contextmanager
from pathlib import Path

import mysql.connector

from catalog import AMENITIES, AREAS, FIXTURES

ROOT = Path(__file__).resolve().parent


def init_demo(path):
    """SQLite riêng cho demo/test. Không sửa lại các phòng đã được người dùng cập nhật."""
    path = Path(path)
    path.parent.mkdir(exist_ok=True, parents=True)
    conn = sqlite3.connect(path)
    try:
        with conn:
            conn.executescript("""
                CREATE TABLE IF NOT EXISTS areas(code TEXT PRIMARY KEY, name TEXT);
                CREATE TABLE IF NOT EXISTS amenities(code TEXT PRIMARY KEY, name TEXT);
                CREATE TABLE IF NOT EXISTS rooms(code TEXT PRIMARY KEY, area TEXT REFERENCES areas,
                    price INTEGER, size REAL, available INTEGER);
                CREATE TABLE IF NOT EXISTS room_amenities(room_code TEXT REFERENCES rooms,
                    amenity_code TEXT REFERENCES amenities, PRIMARY KEY(room_code,amenity_code));
            """)
            for table, items in [('areas', AREAS), ('amenities', AMENITIES)]:
                conn.executemany(f'INSERT OR IGNORE INTO {table} VALUES (?,?)',
                                 [(k, v[0]) for k,v in items.items()])
            for code, area, price, size, status, features in FIXTURES:
                cursor = conn.execute('INSERT OR IGNORE INTO rooms VALUES (?,?,?,?,?)',
                                      (code,area,price*1000,size,status))
                if cursor.rowcount:
                    conn.executemany('INSERT INTO room_amenities VALUES (?,?)',
                                     [(code, a) for a in features.split()])
    finally:
        conn.close()


@contextmanager
def database(demo=None):
    if demo:
        conn = sqlite3.connect(demo)
        conn.execute('PRAGMA foreign_keys=ON')
    else:
        conn = mysql.connector.connect(
            host=os.getenv('MYSQL_HOST','127.0.0.1'), port=int(os.getenv('MYSQL_PORT','3306')),
            user=os.getenv('MYSQL_USER','tro_user'), password=os.getenv('MYSQL_PASSWORD',''),
            database=os.getenv('MYSQL_DATABASE','tro_ai'), charset='utf8mb4',
            connection_timeout=5)
    try:
        cursor = conn.cursor()

        def execute(query, args=()):
            cursor.execute(query.replace('%s','?') if demo else query, tuple(args))
            return cursor

        yield execute
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def search(sql, criteria=None):
    filters, args = [], []
    if criteria is not None:
        filters = ['r.available=1', 'r.area=%s']
        args = [criteria['area']]
        price = criteria['price']
        if 'min' in price:
            filters.append('r.price >= %s')
            args.append(price['min'])
        if 'max' in price:
            filters.append('r.price < %s' if price.get('exclusive') else 'r.price <= %s')
            args.append(price['max'])
        for key in criteria.get('amenities', []):
            filters.append('EXISTS (SELECT 1 FROM room_amenities x WHERE x.room_code=r.code AND x.amenity_code=%s)')
            args.append(key)
    where = ' WHERE ' + ' AND '.join(filters) if filters else ''
    rows = sql("""SELECT r.code,r.area,a.name,r.price,r.size,r.available,m.code,m.name
                  FROM rooms r JOIN areas a ON a.code=r.area
                  LEFT JOIN room_amenities ra ON ra.room_code=r.code
                  LEFT JOIN amenities m ON m.code=ra.amenity_code"""
               + where + ' ORDER BY r.price,r.code,m.code', args).fetchall()
    result = {}
    for code, area, name, price, size, status, feature, label in rows:
        room = result.setdefault(code, dict(code=code,area=area,location=name,price=price,
                                            size=float(size),available=bool(status),amenities=[],labels=[]))
        if feature:
            room['amenities'].append(feature)
            room['labels'].append(label)
    return list(result.values())


def save(sql, room, update=False):
    code = room['code']
    args = (room['area'],room['price'],room['size'],int(room['available']),code)
    if update:
        if not sql('SELECT code FROM rooms WHERE code=%s',(code,)).fetchone():
            raise ValueError('Không tìm thấy mã phòng.')
        sql('UPDATE rooms SET area=%s,price=%s,size=%s,available=%s WHERE code=%s', args)
        sql('DELETE FROM room_amenities WHERE room_code=%s',(code,))
    else:
        sql('INSERT INTO rooms (area,price,size,available,code) VALUES (%s,%s,%s,%s,%s)', args)
    for feature in room['amenities']:
        sql('INSERT INTO room_amenities (room_code,amenity_code) VALUES (%s,%s)', (code,feature))
