SET NAMES utf8mb4;
CREATE DATABASE IF NOT EXISTS tro_ai CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE tro_ai;

CREATE TABLE IF NOT EXISTS areas (
    code VARCHAR(12) PRIMARY KEY,
    name VARCHAR(80) NOT NULL UNIQUE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS amenities (
    code VARCHAR(12) PRIMARY KEY,
    name VARCHAR(80) NOT NULL UNIQUE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS rooms (
    code VARCHAR(16) PRIMARY KEY,
    area VARCHAR(12) NOT NULL,
    price INT NOT NULL CHECK (price > 0),
    size DECIMAL(6,1) NOT NULL CHECK (size > 0),
    available BOOLEAN NOT NULL DEFAULT TRUE,
    FOREIGN KEY (area) REFERENCES areas(code),
    INDEX search_idx (area, available, price, code)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS room_amenities (
    room_code VARCHAR(16) NOT NULL,
    amenity_code VARCHAR(12) NOT NULL,
    PRIMARY KEY (room_code, amenity_code),
    FOREIGN KEY (room_code) REFERENCES rooms(code),
    FOREIGN KEY (amenity_code) REFERENCES amenities(code)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
