"""Chỉ dùng với dữ liệu mẫu tin cậy trong catalog.py."""
from pathlib import Path
from catalog import AREAS, AMENITIES, FIXTURES


def generate():
    yield "SET NAMES utf8mb4;\nUSE tro_ai;\nSTART TRANSACTION;"
    for table, values in [('areas', AREAS), ('amenities', AMENITIES)]:
        for key, names in values.items():
            yield f"INSERT IGNORE INTO {table} (code,name) VALUES ('{key}','{names[0]}');"
    for code, area, price, size, available, features in FIXTURES:
        yield f"\nINSERT IGNORE INTO rooms (code,area,price,size,available) VALUES ('{code}','{area}',{price*1000},{size},{available});"
        yield "SET @new_room = ROW_COUNT();"
        codes = ','.join(f"'{x}'" for x in features.split())
        yield f"INSERT INTO room_amenities (room_code,amenity_code) SELECT '{code}',code FROM amenities WHERE @new_room=1 AND code IN ({codes});"
    yield 'COMMIT;'


if __name__ == '__main__':
    Path(__file__).with_name('seed.sql').write_text('\n'.join(generate())+'\n', encoding='utf8')
