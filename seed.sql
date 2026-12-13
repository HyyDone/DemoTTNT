SET NAMES utf8mb4;
USE tro_ai;
START TRANSACTION;
INSERT IGNORE INTO areas (code,name) VALUES ('BT','Bình Thạnh');
INSERT IGNORE INTO areas (code,name) VALUES ('GV','Gò Vấp');
INSERT IGNORE INTO areas (code,name) VALUES ('TD','Thủ Đức');
INSERT IGNORE INTO areas (code,name) VALUES ('PN','Phú Nhuận');
INSERT IGNORE INTO areas (code,name) VALUES ('TB','Tân Bình');
INSERT IGNORE INTO areas (code,name) VALUES ('Q7','Quận 7');
INSERT IGNORE INTO areas (code,name) VALUES ('Q1','Quận 1');
INSERT IGNORE INTO areas (code,name) VALUES ('Q3','Quận 3');
INSERT IGNORE INTO amenities (code,name) VALUES ('AC','Máy lạnh');
INSERT IGNORE INTO amenities (code,name) VALUES ('BAL','Ban công');
INSERT IGNORE INTO amenities (code,name) VALUES ('LOFT','Gác lửng');
INSERT IGNORE INTO amenities (code,name) VALUES ('WC','WC riêng');
INSERT IGNORE INTO amenities (code,name) VALUES ('WIFI','Wi-Fi');
INSERT IGNORE INTO amenities (code,name) VALUES ('PARK','Chỗ để xe');
INSERT IGNORE INTO amenities (code,name) VALUES ('FURN','Nội thất');
INSERT IGNORE INTO amenities (code,name) VALUES ('PET','Cho nuôi thú cưng');
INSERT IGNORE INTO amenities (code,name) VALUES ('WASH','Máy giặt');

INSERT IGNORE INTO rooms (code,area,price,size,available) VALUES ('BT01','BT',3200000,18,1);
SET @new_room = ROW_COUNT();
INSERT INTO room_amenities (room_code,amenity_code) SELECT 'BT01',code FROM amenities WHERE @new_room=1 AND code IN ('WC','WIFI','LOFT');

INSERT IGNORE INTO rooms (code,area,price,size,available) VALUES ('BT02','BT',3800000,22,1);
SET @new_room = ROW_COUNT();
INSERT INTO room_amenities (room_code,amenity_code) SELECT 'BT02',code FROM amenities WHERE @new_room=1 AND code IN ('AC','WC','WIFI','PARK');

INSERT IGNORE INTO rooms (code,area,price,size,available) VALUES ('BT03','BT',4000000,25,1);
SET @new_room = ROW_COUNT();
INSERT INTO room_amenities (room_code,amenity_code) SELECT 'BT03',code FROM amenities WHERE @new_room=1 AND code IN ('AC','BAL','WC','WIFI');

INSERT IGNORE INTO rooms (code,area,price,size,available) VALUES ('BT04','BT',4500000,28,1);
SET @new_room = ROW_COUNT();
INSERT INTO room_amenities (room_code,amenity_code) SELECT 'BT04',code FROM amenities WHERE @new_room=1 AND code IN ('AC','BAL','WC','FURN','WASH');

INSERT IGNORE INTO rooms (code,area,price,size,available) VALUES ('BT05','BT',3500000,20,0);
SET @new_room = ROW_COUNT();
INSERT INTO room_amenities (room_code,amenity_code) SELECT 'BT05',code FROM amenities WHERE @new_room=1 AND code IN ('AC','BAL','WC');

INSERT IGNORE INTO rooms (code,area,price,size,available) VALUES ('BT06','BT',3800000,24,1);
SET @new_room = ROW_COUNT();
INSERT INTO room_amenities (room_code,amenity_code) SELECT 'BT06',code FROM amenities WHERE @new_room=1 AND code IN ('BAL','LOFT','PARK');

INSERT IGNORE INTO rooms (code,area,price,size,available) VALUES ('GV01','GV',2600000,16,1);
SET @new_room = ROW_COUNT();
INSERT INTO room_amenities (room_code,amenity_code) SELECT 'GV01',code FROM amenities WHERE @new_room=1 AND code IN ('WIFI','WC');

INSERT IGNORE INTO rooms (code,area,price,size,available) VALUES ('GV02','GV',3300000,20,1);
SET @new_room = ROW_COUNT();
INSERT INTO room_amenities (room_code,amenity_code) SELECT 'GV02',code FROM amenities WHERE @new_room=1 AND code IN ('AC','WC','PARK');

INSERT IGNORE INTO rooms (code,area,price,size,available) VALUES ('GV03','GV',4200000,26,1);
SET @new_room = ROW_COUNT();
INSERT INTO room_amenities (room_code,amenity_code) SELECT 'GV03',code FROM amenities WHERE @new_room=1 AND code IN ('AC','BAL','WC','PET');

INSERT IGNORE INTO rooms (code,area,price,size,available) VALUES ('GV04','GV',4600000,30,1);
SET @new_room = ROW_COUNT();
INSERT INTO room_amenities (room_code,amenity_code) SELECT 'GV04',code FROM amenities WHERE @new_room=1 AND code IN ('AC','FURN','WASH');

INSERT IGNORE INTO rooms (code,area,price,size,available) VALUES ('TD01','TD',2000000,15,1);
SET @new_room = ROW_COUNT();
INSERT INTO room_amenities (room_code,amenity_code) SELECT 'TD01',code FROM amenities WHERE @new_room=1 AND code IN ('WIFI','PARK');

INSERT IGNORE INTO rooms (code,area,price,size,available) VALUES ('TD02','TD',2700000,18,1);
SET @new_room = ROW_COUNT();
INSERT INTO room_amenities (room_code,amenity_code) SELECT 'TD02',code FROM amenities WHERE @new_room=1 AND code IN ('LOFT','WC','WIFI');

INSERT IGNORE INTO rooms (code,area,price,size,available) VALUES ('TD03','TD',3500000,24,1);
SET @new_room = ROW_COUNT();
INSERT INTO room_amenities (room_code,amenity_code) SELECT 'TD03',code FROM amenities WHERE @new_room=1 AND code IN ('LOFT','AC','WC','WIFI','PARK');

INSERT IGNORE INTO rooms (code,area,price,size,available) VALUES ('TD04','TD',3900000,28,0);
SET @new_room = ROW_COUNT();
INSERT INTO room_amenities (room_code,amenity_code) SELECT 'TD04',code FROM amenities WHERE @new_room=1 AND code IN ('AC','FURN');

INSERT IGNORE INTO rooms (code,area,price,size,available) VALUES ('PN01','PN',3700000,20,1);
SET @new_room = ROW_COUNT();
INSERT INTO room_amenities (room_code,amenity_code) SELECT 'PN01',code FROM amenities WHERE @new_room=1 AND code IN ('AC','WC','WIFI');

INSERT IGNORE INTO rooms (code,area,price,size,available) VALUES ('PN02','PN',5000000,30,1);
SET @new_room = ROW_COUNT();
INSERT INTO room_amenities (room_code,amenity_code) SELECT 'PN02',code FROM amenities WHERE @new_room=1 AND code IN ('AC','FURN','BAL','PET','WASH');

INSERT IGNORE INTO rooms (code,area,price,size,available) VALUES ('TB01','TB',3100000,19,1);
SET @new_room = ROW_COUNT();
INSERT INTO room_amenities (room_code,amenity_code) SELECT 'TB01',code FROM amenities WHERE @new_room=1 AND code IN ('LOFT','WIFI','PARK');

INSERT IGNORE INTO rooms (code,area,price,size,available) VALUES ('TB02','TB',3900000,24,1);
SET @new_room = ROW_COUNT();
INSERT INTO room_amenities (room_code,amenity_code) SELECT 'TB02',code FROM amenities WHERE @new_room=1 AND code IN ('AC','WC','PET');

INSERT IGNORE INTO rooms (code,area,price,size,available) VALUES ('TB03','TB',4400000,25,1);
SET @new_room = ROW_COUNT();
INSERT INTO room_amenities (room_code,amenity_code) SELECT 'TB03',code FROM amenities WHERE @new_room=1 AND code IN ('AC','BAL','PARK','WASH');

INSERT IGNORE INTO rooms (code,area,price,size,available) VALUES ('Q701','Q7',3000000,20,1);
SET @new_room = ROW_COUNT();
INSERT INTO room_amenities (room_code,amenity_code) SELECT 'Q701',code FROM amenities WHERE @new_room=1 AND code IN ('PARK','WIFI','WC');

INSERT IGNORE INTO rooms (code,area,price,size,available) VALUES ('Q702','Q7',4300000,26,1);
SET @new_room = ROW_COUNT();
INSERT INTO room_amenities (room_code,amenity_code) SELECT 'Q702',code FROM amenities WHERE @new_room=1 AND code IN ('AC','BAL','WC');

INSERT IGNORE INTO rooms (code,area,price,size,available) VALUES ('Q703','Q7',5500000,32,1);
SET @new_room = ROW_COUNT();
INSERT INTO room_amenities (room_code,amenity_code) SELECT 'Q703',code FROM amenities WHERE @new_room=1 AND code IN ('AC','FURN','WASH','PET');

INSERT IGNORE INTO rooms (code,area,price,size,available) VALUES ('Q101','Q1',5200000,23,1);
SET @new_room = ROW_COUNT();
INSERT INTO room_amenities (room_code,amenity_code) SELECT 'Q101',code FROM amenities WHERE @new_room=1 AND code IN ('AC','WC','WIFI');

INSERT IGNORE INTO rooms (code,area,price,size,available) VALUES ('Q102','Q1',6800000,32,1);
SET @new_room = ROW_COUNT();
INSERT INTO room_amenities (room_code,amenity_code) SELECT 'Q102',code FROM amenities WHERE @new_room=1 AND code IN ('AC','FURN','BAL','WASH');

INSERT IGNORE INTO rooms (code,area,price,size,available) VALUES ('Q301','Q3',4200000,21,1);
SET @new_room = ROW_COUNT();
INSERT INTO room_amenities (room_code,amenity_code) SELECT 'Q301',code FROM amenities WHERE @new_room=1 AND code IN ('AC','WC');

INSERT IGNORE INTO rooms (code,area,price,size,available) VALUES ('Q302','Q3',4900000,25,1);
SET @new_room = ROW_COUNT();
INSERT INTO room_amenities (room_code,amenity_code) SELECT 'Q302',code FROM amenities WHERE @new_room=1 AND code IN ('AC','WIFI','PARK','BAL');
COMMIT;
