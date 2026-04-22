-- ============================================
-- НАСТРОЙКА РЕЖИМОВ SQL
-- ============================================

SET @OLD_UNIQUE_CHECKS=@@UNIQUE_CHECKS, UNIQUE_CHECKS=0;
SET @OLD_FOREIGN_KEY_CHECKS=@@FOREIGN_KEY_CHECKS, FOREIGN_KEY_CHECKS=0;
SET @OLD_SQL_MODE=@@SQL_MODE, SQL_MODE='ONLY_FULL_GROUP_BY,STRICT_TRANS_TABLES,NO_ZERO_IN_DATE,NO_ZERO_DATE,ERROR_FOR_DIVISION_BY_ZERO,NO_ENGINE_SUBSTITUTION';

-- ============================================
-- УДАЛЕНИЕ СУЩЕСТВУЮЩЕЙ БАЗЫ ДАННЫХ
-- ============================================

-- Удаляем базу данных, если она существует (полный сброс)
DROP DATABASE IF EXISTS `gospital`;

-- ============================================
-- СОЗДАНИЕ СХЕМЫ БАЗЫ ДАННЫХ
-- ============================================

-- Создание схемы (базы данных)
CREATE SCHEMA IF NOT EXISTS `gospital` DEFAULT CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci;
USE `gospital`;

-- ============================================
-- СОЗДАНИЕ ТАБЛИЦ
-- ============================================

-- Таблица отделений
CREATE TABLE IF NOT EXISTS `gospital`.`otdelenie` (
  `id_otdelenie` INT UNSIGNED NOT NULL AUTO_INCREMENT,
  `name_otd` VARCHAR(45) NOT NULL,
  `chislo_palat` INT UNSIGNED NULL DEFAULT NULL,
  `floor` INT NULL DEFAULT NULL,
  PRIMARY KEY (`id_otdelenie`),
  UNIQUE INDEX `id_otdelenie_UNIQUE` (`id_otdelenie` ASC) VISIBLE
) ENGINE = InnoDB AUTO_INCREMENT = 5 DEFAULT CHARACTER SET = utf8mb4 COLLATE = utf8mb4_0900_ai_ci;

-- Таблица врачей
CREATE TABLE IF NOT EXISTS `gospital`.`doctor` (
  `id_doctor` INT UNSIGNED NOT NULL AUTO_INCREMENT,
  `pasportnie_dannie_doctor` INT UNSIGNED NOT NULL,
  `FIO` VARCHAR(45) NOT NULL,
  `specializacia` VARCHAR(100) NOT NULL,
  `adres` VARCHAR(100) NULL DEFAULT NULL,
  `god_rojdenia` INT UNSIGNED NOT NULL,
  `date_start_work` DATE NOT NULL,
  `date_stop_work` DATE NOT NULL,
  PRIMARY KEY (`id_doctor`),
  UNIQUE INDEX `id_doctor_UNIQUE` (`id_doctor` ASC) VISIBLE,
  UNIQUE INDEX `pasportnie_dannie_UNIQUE` (`pasportnie_dannie_doctor` ASC) VISIBLE
) ENGINE = InnoDB AUTO_INCREMENT = 16 DEFAULT CHARACTER SET = utf8mb4 COLLATE = utf8mb4_0900_ai_ci;

-- Таблица главных врачей отделений (многие-ко-многим)
CREATE TABLE IF NOT EXISTS `gospital`.`glav_doctor` (
  `id_doctor` INT UNSIGNED NOT NULL,
  `id_otdelenie` INT UNSIGNED NOT NULL,
  `is_head` BOOLEAN DEFAULT FALSE,
  `date_assignment` DATE,
  PRIMARY KEY (`id_doctor`, `id_otdelenie`),
  INDEX `fk_doctor_otdelenie_doctor_idx` (`id_doctor` ASC) VISIBLE,
  INDEX `fk_doctor_otdelenie_otdelenie_idx` (`id_otdelenie` ASC) VISIBLE,
  CONSTRAINT `fk_doctor_otdelenie_doctor`
    FOREIGN KEY (`id_doctor`)
    REFERENCES `gospital`.`doctor` (`id_doctor`)
    ON DELETE CASCADE,
  CONSTRAINT `fk_doctor_otdelenie_otdelenie`
    FOREIGN KEY (`id_otdelenie`)
    REFERENCES `gospital`.`otdelenie` (`id_otdelenie`)
    ON DELETE CASCADE
) ENGINE = InnoDB DEFAULT CHARACTER SET = utf8mb4 COLLATE = utf8mb4_0900_ai_ci;

-- Таблица палат
CREATE TABLE IF NOT EXISTS `gospital`.`Palata` (
  `id_palati` INT UNSIGNED NOT NULL AUTO_INCREMENT,
  `id_otdelenia` INT UNSIGNED NOT NULL,
  `nomer_palati` INT UNSIGNED NOT NULL,
  `type_palati` VARCHAR(45) NOT NULL,
  `chislo_mest` INT UNSIGNED NOT NULL,
  PRIMARY KEY (`id_palati`),
  UNIQUE INDEX `id_palati_UNIQUE` (`id_palati` ASC) VISIBLE,
  UNIQUE INDEX `nomer_palati_UNIQUE` (`nomer_palati` ASC) VISIBLE,
  CONSTRAINT `fk_Palata_otdelenie_`
    FOREIGN KEY (`id_otdelenia`)
    REFERENCES `gospital`.`otdelenie` (`id_otdelenie`)
) ENGINE = InnoDB DEFAULT CHARACTER SET = utf8mb4 COLLATE = utf8mb4_0900_ai_ci;

-- Таблица пациентов
CREATE TABLE IF NOT EXISTS `gospital`.`Patient` (
  `pasportnie_dannie_pac` INT UNSIGNED NOT NULL,
  `data_rojdenia` DATE NOT NULL,
  `id_palati` INT UNSIGNED NOT NULL,
  `adres_pac` VARCHAR(255) NOT NULL,
  `id_otdelenia` INT UNSIGNED NOT NULL,
  `id_doctor` INT UNSIGNED NOT NULL,
  PRIMARY KEY (`pasportnie_dannie_pac`),
  UNIQUE INDEX `pasportnie_dannie_pac_UNIQUE` (`pasportnie_dannie_pac` ASC) VISIBLE,
  INDEX `fk_Patient_otdelenie_id_idx` (`id_otdelenia` ASC) VISIBLE,
  INDEX `fk_Patient_palata_id_idx` (`id_palati` ASC) VISIBLE,
  INDEX `fk_Patient_doctor_id_idx` (`id_doctor` ASC) VISIBLE,
  CONSTRAINT `fk_Patient_doctor_id`
    FOREIGN KEY (`id_doctor`)
    REFERENCES `gospital`.`doctor` (`id_doctor`),
  CONSTRAINT `fk_Patient_otdelenie_id`
    FOREIGN KEY (`id_otdelenia`)
    REFERENCES `gospital`.`otdelenie` (`id_otdelenie`),
  CONSTRAINT `fk_Patient_palata_id`
    FOREIGN KEY (`id_palati`)
    REFERENCES `gospital`.`Palata` (`id_palati`)
) ENGINE = InnoDB DEFAULT CHARACTER SET = utf8mb4 COLLATE = utf8mb4_0900_ai_ci;

-- Таблица историй болезни
CREATE TABLE IF NOT EXISTS `gospital`.`Istoria_bolezni` (
  `id_idistoria_bolezni` INT UNSIGNED NOT NULL AUTO_INCREMENT,
  `main_diagnoz` INT UNSIGNED NOT NULL,
  `data_postuplenia` DATE NOT NULL,
  `data_vipiski` DATE NULL DEFAULT NULL,
  `pasportnie_dannie_pacienta` INT UNSIGNED NOT NULL,
  PRIMARY KEY (`id_idistoria_bolezni`),
  UNIQUE INDEX `idistoria_bolezni_id_UNIQUE` (`id_idistoria_bolezni` ASC) VISIBLE,
  INDEX `fk_istoria_bolezni_pd_pac_idx` (`pasportnie_dannie_pacienta` ASC) VISIBLE,
  CONSTRAINT `fk_istoria_bolezni_pd_pac`
    FOREIGN KEY (`pasportnie_dannie_pacienta`)
    REFERENCES `gospital`.`Patient` (`pasportnie_dannie_pac`)
) ENGINE = InnoDB DEFAULT CHARACTER SET = utf8mb4 COLLATE = utf8mb4_0900_ai_ci;

-- Таблица консультаций
CREATE TABLE IF NOT EXISTS `gospital`.`Consultacia` (
  `id_consultacia` INT UNSIGNED NOT NULL AUTO_INCREMENT,
  `naznachenia` VARCHAR(255) NOT NULL,
  `nabludenia` VARCHAR(255) NOT NULL,
  `idistoria_bolezni_id` INT UNSIGNED NOT NULL,
  `doctor_id` INT UNSIGNED NOT NULL,
  PRIMARY KEY (`id_consultacia`),
  UNIQUE INDEX `id_consultacia_UNIQUE` (`id_consultacia` ASC) VISIBLE,
  INDEX `fk_Consultacia_doctor_id_idx` (`doctor_id` ASC) VISIBLE,
  INDEX `fk_Consultacia_istoria_bolezni_id_idx` (`idistoria_bolezni_id` ASC) VISIBLE,
  CONSTRAINT `fk_Consultacia_doctor_id`
    FOREIGN KEY (`doctor_id`)
    REFERENCES `gospital`.`doctor` (`id_doctor`),
  CONSTRAINT `fk_Consultacia_istoria_bolezni_id`
    FOREIGN KEY (`idistoria_bolezni_id`)
    REFERENCES `gospital`.`Istoria_bolezni` (`id_idistoria_bolezni`)
) ENGINE = InnoDB AUTO_INCREMENT = 3 DEFAULT CHARACTER SET = utf8mb4 COLLATE = utf8mb4_0900_ai_ci;

-- Таблица внутренних пользователей (персонал)
CREATE TABLE IF NOT EXISTS `gospital`.`internal_users` (
  `id` INT NOT NULL AUTO_INCREMENT,
  `login` VARCHAR(50) NOT NULL,
  `password` VARCHAR(255) NOT NULL,
  `role` VARCHAR(50) NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE INDEX `login_UNIQUE` (`login` ASC) VISIBLE
) ENGINE = InnoDB DEFAULT CHARACTER SET = utf8mb4 COLLATE = utf8mb4_0900_ai_ci;

-- Таблица внешних пользователей (пациенты)
CREATE TABLE IF NOT EXISTS `gospital`.`external_users` (
  `id` INT NOT NULL AUTO_INCREMENT,
  `login` VARCHAR(50) NOT NULL,
  `password` VARCHAR(255) NOT NULL,
  `role` VARCHAR(50) NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE INDEX `login_UNIQUE` (`login` ASC) VISIBLE
) ENGINE = InnoDB DEFAULT CHARACTER SET = utf8mb4 COLLATE = utf8mb4_0900_ai_ci;

-- ============================================
-- МОДИФИКАЦИЯ ТАБЛИЦ И ДОБАВЛЕНИЕ ДАННЫХ
-- ============================================

-- Временное отключение проверки внешних ключей для модификации таблиц
SET FOREIGN_KEY_CHECKS = 0;

-- Добавление столбца doctor_id к таблице internal_users
ALTER TABLE internal_users
ADD COLUMN doctor_id INT UNSIGNED DEFAULT NULL,
ADD CONSTRAINT fk_internal_doctor FOREIGN KEY(doctor_id) REFERENCES doctor(id_doctor);

-- Добавление столбца patient_passport к таблице external_users
ALTER TABLE external_users
ADD COLUMN patient_passport INT UNSIGNED DEFAULT NULL,
ADD CONSTRAINT fk_external_patient FOREIGN KEY(patient_passport) REFERENCES patient(pasportnie_dannie_pac);

-- Вставка тестовых данных внутренних пользователей (персонал)
INSERT INTO internal_users (login, password, role, doctor_id) VALUES
('sys_admin', 'admin123', 'admin', NULL),
('head', 'head', 'head', 1),
('doc', 'doc', 'phys', 2),
('helpdoc', 'helpdoc', 'helpphys', 4)
ON DUPLICATE KEY UPDATE doctor_id = VALUES(doctor_id);

-- Вставка тестовых данных внешних пользователей (пациенты)
INSERT INTO external_users (login, password, role, patient_passport) VALUES
('patient001', 'patient123', 'patient', 111111),
('patient002', 'patient456', 'patient', 222222)
ON DUPLICATE KEY UPDATE patient_passport = VALUES(patient_passport);

-- Включение проверки внешних ключей
SET FOREIGN_KEY_CHECKS = 1;

-- ============================================
-- ВОССТАНОВЛЕНИЕ РЕЖИМОВ SQL
-- ============================================

SET SQL_MODE=@OLD_SQL_MODE;
SET FOREIGN_KEY_CHECKS=@OLD_FOREIGN_KEY_CHECKS;
SET UNIQUE_CHECKS=@OLD_UNIQUE_CHECKS;