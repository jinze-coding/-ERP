-- MySQL dump 10.13  Distrib 8.4.9, for macos26.4 (arm64)
--
-- Host: 127.0.0.1    Database: stone_erp
-- ------------------------------------------------------
-- Server version	8.4.9

/*!40101 SET @OLD_CHARACTER_SET_CLIENT=@@CHARACTER_SET_CLIENT */;
/*!40101 SET @OLD_CHARACTER_SET_RESULTS=@@CHARACTER_SET_RESULTS */;
/*!40101 SET @OLD_COLLATION_CONNECTION=@@COLLATION_CONNECTION */;
/*!50503 SET NAMES utf8mb4 */;
/*!40103 SET @OLD_TIME_ZONE=@@TIME_ZONE */;
/*!40103 SET TIME_ZONE='+00:00' */;
/*!40014 SET @OLD_UNIQUE_CHECKS=@@UNIQUE_CHECKS, UNIQUE_CHECKS=0 */;
/*!40014 SET @OLD_FOREIGN_KEY_CHECKS=@@FOREIGN_KEY_CHECKS, FOREIGN_KEY_CHECKS=0 */;
/*!40101 SET @OLD_SQL_MODE=@@SQL_MODE, SQL_MODE='NO_AUTO_VALUE_ON_ZERO' */;
/*!40111 SET @OLD_SQL_NOTES=@@SQL_NOTES, SQL_NOTES=0 */;

--
-- Table structure for table `alert_alert`
--

DROP TABLE IF EXISTS `alert_alert`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `alert_alert` (
  `id` bigint NOT NULL AUTO_INCREMENT,
  `alert_no` varchar(50) NOT NULL,
  `alert_type` varchar(20) NOT NULL,
  `alert_level` varchar(20) NOT NULL,
  `title` varchar(300) NOT NULL,
  `content` longtext NOT NULL,
  `source` varchar(100) NOT NULL,
  `status` varchar(20) NOT NULL,
  `is_read` tinyint(1) NOT NULL,
  `handler` varchar(100) NOT NULL,
  `handle_time` datetime(6) DEFAULT NULL,
  `resolved_time` datetime(6) DEFAULT NULL,
  `remark` longtext NOT NULL,
  `created_at` datetime(6) NOT NULL,
  `updated_at` datetime(6) NOT NULL,
  `project_id` bigint DEFAULT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `alert_no` (`alert_no`),
  KEY `alert_alert_project_id_04a98074_fk_project_project_id` (`project_id`),
  CONSTRAINT `alert_alert_project_id_04a98074_fk_project_project_id` FOREIGN KEY (`project_id`) REFERENCES `project_project` (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `alert_alerthandlerecord`
--

DROP TABLE IF EXISTS `alert_alerthandlerecord`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `alert_alerthandlerecord` (
  `id` bigint NOT NULL AUTO_INCREMENT,
  `handle_type` varchar(50) NOT NULL,
  `handle_content` longtext NOT NULL,
  `handler` varchar(100) NOT NULL,
  `created_at` datetime(6) NOT NULL,
  `alert_id` bigint NOT NULL,
  PRIMARY KEY (`id`),
  KEY `alert_alerthandlerecord_alert_id_87a74b95_fk_alert_alert_id` (`alert_id`),
  CONSTRAINT `alert_alerthandlerecord_alert_id_87a74b95_fk_alert_alert_id` FOREIGN KEY (`alert_id`) REFERENCES `alert_alert` (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `auth_group`
--

DROP TABLE IF EXISTS `auth_group`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `auth_group` (
  `id` int NOT NULL AUTO_INCREMENT,
  `name` varchar(150) NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `name` (`name`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `auth_group_permissions`
--

DROP TABLE IF EXISTS `auth_group_permissions`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `auth_group_permissions` (
  `id` bigint NOT NULL AUTO_INCREMENT,
  `group_id` int NOT NULL,
  `permission_id` int NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `auth_group_permissions_group_id_permission_id_0cd325b0_uniq` (`group_id`,`permission_id`),
  KEY `auth_group_permissio_permission_id_84c5c92e_fk_auth_perm` (`permission_id`),
  CONSTRAINT `auth_group_permissio_permission_id_84c5c92e_fk_auth_perm` FOREIGN KEY (`permission_id`) REFERENCES `auth_permission` (`id`),
  CONSTRAINT `auth_group_permissions_group_id_b120cbf9_fk_auth_group_id` FOREIGN KEY (`group_id`) REFERENCES `auth_group` (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `auth_permission`
--

DROP TABLE IF EXISTS `auth_permission`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `auth_permission` (
  `id` int NOT NULL AUTO_INCREMENT,
  `name` varchar(255) NOT NULL,
  `content_type_id` int NOT NULL,
  `codename` varchar(100) NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `auth_permission_content_type_id_codename_01ab375a_uniq` (`content_type_id`,`codename`),
  CONSTRAINT `auth_permission_content_type_id_2f476e4b_fk_django_co` FOREIGN KEY (`content_type_id`) REFERENCES `django_content_type` (`id`)
) ENGINE=InnoDB AUTO_INCREMENT=333 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `auth_user`
--

DROP TABLE IF EXISTS `auth_user`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `auth_user` (
  `id` int NOT NULL AUTO_INCREMENT,
  `password` varchar(128) NOT NULL,
  `last_login` datetime(6) DEFAULT NULL,
  `is_superuser` tinyint(1) NOT NULL,
  `username` varchar(150) NOT NULL,
  `first_name` varchar(150) NOT NULL,
  `last_name` varchar(150) NOT NULL,
  `email` varchar(254) NOT NULL,
  `is_staff` tinyint(1) NOT NULL,
  `is_active` tinyint(1) NOT NULL,
  `date_joined` datetime(6) NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `username` (`username`)
) ENGINE=InnoDB AUTO_INCREMENT=2 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `auth_user_groups`
--

DROP TABLE IF EXISTS `auth_user_groups`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `auth_user_groups` (
  `id` bigint NOT NULL AUTO_INCREMENT,
  `user_id` int NOT NULL,
  `group_id` int NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `auth_user_groups_user_id_group_id_94350c0c_uniq` (`user_id`,`group_id`),
  KEY `auth_user_groups_group_id_97559544_fk_auth_group_id` (`group_id`),
  CONSTRAINT `auth_user_groups_group_id_97559544_fk_auth_group_id` FOREIGN KEY (`group_id`) REFERENCES `auth_group` (`id`),
  CONSTRAINT `auth_user_groups_user_id_6a12ed8b_fk_auth_user_id` FOREIGN KEY (`user_id`) REFERENCES `auth_user` (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `auth_user_user_permissions`
--

DROP TABLE IF EXISTS `auth_user_user_permissions`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `auth_user_user_permissions` (
  `id` bigint NOT NULL AUTO_INCREMENT,
  `user_id` int NOT NULL,
  `permission_id` int NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `auth_user_user_permissions_user_id_permission_id_14a6b632_uniq` (`user_id`,`permission_id`),
  KEY `auth_user_user_permi_permission_id_1fbb5f2c_fk_auth_perm` (`permission_id`),
  CONSTRAINT `auth_user_user_permi_permission_id_1fbb5f2c_fk_auth_perm` FOREIGN KEY (`permission_id`) REFERENCES `auth_permission` (`id`),
  CONSTRAINT `auth_user_user_permissions_user_id_a95ead1b_fk_auth_user_id` FOREIGN KEY (`user_id`) REFERENCES `auth_user` (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `base_info_pricetype`
--

DROP TABLE IF EXISTS `base_info_pricetype`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `base_info_pricetype` (
  `id` bigint NOT NULL AUTO_INCREMENT,
  `name` varchar(100) NOT NULL,
  `code` varchar(50) NOT NULL,
  `description` longtext NOT NULL,
  `is_active` tinyint(1) NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `code` (`code`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `base_info_product`
--

DROP TABLE IF EXISTS `base_info_product`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `base_info_product` (
  `id` bigint NOT NULL AUTO_INCREMENT,
  `code` varchar(50) NOT NULL,
  `name` varchar(200) NOT NULL,
  `specification` varchar(100) NOT NULL,
  `unit` varchar(20) NOT NULL,
  `default_tax_template` varchar(50) NOT NULL,
  `default_qc_template` varchar(50) NOT NULL,
  `default_reward_template` varchar(50) NOT NULL,
  `is_active` tinyint(1) NOT NULL,
  `created_at` datetime(6) NOT NULL,
  `updated_at` datetime(6) NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `code` (`code`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `base_info_unit`
--

DROP TABLE IF EXISTS `base_info_unit`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `base_info_unit` (
  `id` bigint NOT NULL AUTO_INCREMENT,
  `name` varchar(50) NOT NULL,
  `code` varchar(20) NOT NULL,
  `is_active` tinyint(1) NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `code` (`code`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `base_info_warehouse`
--

DROP TABLE IF EXISTS `base_info_warehouse`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `base_info_warehouse` (
  `id` bigint NOT NULL AUTO_INCREMENT,
  `name` varchar(200) NOT NULL,
  `warehouse_type` varchar(20) NOT NULL,
  `address` varchar(500) NOT NULL,
  `contact` varchar(100) NOT NULL,
  `phone` varchar(30) NOT NULL,
  `capacity` decimal(10,2) NOT NULL,
  `remark` longtext NOT NULL,
  `is_active` tinyint(1) NOT NULL,
  `created_at` datetime(6) NOT NULL,
  `updated_at` datetime(6) NOT NULL,
  PRIMARY KEY (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `certificate_certificaterecord`
--

DROP TABLE IF EXISTS `certificate_certificaterecord`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `certificate_certificaterecord` (
  `id` bigint NOT NULL AUTO_INCREMENT,
  `cert_type` varchar(20) NOT NULL,
  `certificate_no` varchar(100) NOT NULL,
  `issuer` varchar(200) NOT NULL,
  `issue_date` date DEFAULT NULL,
  `expire_date` date DEFAULT NULL,
  `file_path` varchar(500) NOT NULL,
  `file_name` varchar(200) NOT NULL,
  `status` varchar(20) NOT NULL,
  `reviewer` varchar(100) NOT NULL,
  `reviewed_at` datetime(6) DEFAULT NULL,
  `review_remark` longtext NOT NULL,
  `archived_at` datetime(6) DEFAULT NULL,
  `archive_location` varchar(200) NOT NULL,
  `remark` longtext NOT NULL,
  `created_at` datetime(6) NOT NULL,
  `updated_at` datetime(6) NOT NULL,
  `project_id` bigint NOT NULL,
  `history` json NOT NULL DEFAULT (_utf8mb4'[]'),
  `is_required` tinyint(1) NOT NULL,
  `level` varchar(20) NOT NULL,
  PRIMARY KEY (`id`),
  KEY `certificate_certific_project_id_562b5de7_fk_project_p` (`project_id`),
  CONSTRAINT `certificate_certific_project_id_562b5de7_fk_project_p` FOREIGN KEY (`project_id`) REFERENCES `project_project` (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `certificate_certificatetemplate`
--

DROP TABLE IF EXISTS `certificate_certificatetemplate`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `certificate_certificatetemplate` (
  `id` bigint NOT NULL AUTO_INCREMENT,
  `name` varchar(100) NOT NULL,
  `is_required` tinyint(1) NOT NULL,
  `valid_days` int DEFAULT NULL,
  `remark` longtext NOT NULL,
  `is_active` tinyint(1) NOT NULL,
  `created_at` datetime(6) NOT NULL,
  `level` varchar(20) NOT NULL,
  PRIMARY KEY (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `common_product`
--

DROP TABLE IF EXISTS `common_product`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `common_product` (
  `id` bigint NOT NULL AUTO_INCREMENT,
  `code` varchar(50) NOT NULL,
  `name` varchar(200) NOT NULL,
  `spec` varchar(200) NOT NULL,
  `color` varchar(100) NOT NULL,
  `origin` varchar(100) NOT NULL,
  `remark` longtext NOT NULL,
  `is_active` tinyint(1) NOT NULL,
  `created_at` datetime(6) NOT NULL,
  `category_id` bigint NOT NULL,
  `unit_id` bigint NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `code` (`code`),
  KEY `common_product_category_id_1ef2ecf4_fk_common_productcategory_id` (`category_id`),
  KEY `common_product_unit_id_da924bc5_fk_common_unit_id` (`unit_id`),
  CONSTRAINT `common_product_category_id_1ef2ecf4_fk_common_productcategory_id` FOREIGN KEY (`category_id`) REFERENCES `common_productcategory` (`id`),
  CONSTRAINT `common_product_unit_id_da924bc5_fk_common_unit_id` FOREIGN KEY (`unit_id`) REFERENCES `common_unit` (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `common_productcategory`
--

DROP TABLE IF EXISTS `common_productcategory`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `common_productcategory` (
  `id` bigint NOT NULL AUTO_INCREMENT,
  `name` varchar(100) NOT NULL,
  `remark` longtext NOT NULL,
  `created_at` datetime(6) NOT NULL,
  `parent_id` bigint DEFAULT NULL,
  PRIMARY KEY (`id`),
  KEY `common_productcatego_parent_id_98c8d22d_fk_common_pr` (`parent_id`),
  CONSTRAINT `common_productcatego_parent_id_98c8d22d_fk_common_pr` FOREIGN KEY (`parent_id`) REFERENCES `common_productcategory` (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `common_unit`
--

DROP TABLE IF EXISTS `common_unit`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `common_unit` (
  `id` bigint NOT NULL AUTO_INCREMENT,
  `name` varchar(20) NOT NULL,
  `code` varchar(10) NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `code` (`code`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `contract_contract`
--

DROP TABLE IF EXISTS `contract_contract`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `contract_contract` (
  `id` bigint NOT NULL AUTO_INCREMENT,
  `contract_no` varchar(50) NOT NULL,
  `contract_type` varchar(20) NOT NULL,
  `title` varchar(300) NOT NULL,
  `sign_date` date DEFAULT NULL,
  `start_date` date DEFAULT NULL,
  `end_date` date DEFAULT NULL,
  `total_amount` decimal(15,2) NOT NULL,
  `status` varchar(20) NOT NULL,
  `remark` longtext NOT NULL,
  `created_at` datetime(6) NOT NULL,
  `updated_at` datetime(6) NOT NULL,
  `customer_id` bigint NOT NULL,
  `supplier_id` bigint NOT NULL,
  `approval_date` datetime(6) DEFAULT NULL,
  `approval_remark` longtext NOT NULL DEFAULT (_utf8mb4''),
  `approval_status` varchar(20) NOT NULL,
  `approver` varchar(100) NOT NULL,
  `arrival_station` varchar(200) NOT NULL,
  `contract_qty` decimal(10,3) DEFAULT NULL,
  `departure_place` varchar(200) NOT NULL,
  `effective_date` date DEFAULT NULL,
  `goods_name` varchar(200) NOT NULL,
  `prepay_ratio` decimal(5,2) DEFAULT NULL,
  `pricing_mode` varchar(50) NOT NULL,
  `qc_template` varchar(50) NOT NULL,
  `reward_template` varchar(50) NOT NULL,
  `tailpay_ratio` decimal(5,2) DEFAULT NULL,
  `tax_template` varchar(50) NOT NULL,
  `transport_mode` varchar(50) NOT NULL,
  `unit_price` decimal(10,2) DEFAULT NULL,
  `unload_place` varchar(200) NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `contract_no` (`contract_no`),
  KEY `contract_contract_customer_id_01e9b7ca_fk_partner_partner_id` (`customer_id`),
  KEY `contract_contract_supplier_id_c35b1778_fk_partner_partner_id` (`supplier_id`),
  CONSTRAINT `contract_contract_customer_id_01e9b7ca_fk_partner_partner_id` FOREIGN KEY (`customer_id`) REFERENCES `partner_partner` (`id`),
  CONSTRAINT `contract_contract_supplier_id_c35b1778_fk_partner_partner_id` FOREIGN KEY (`supplier_id`) REFERENCES `partner_partner` (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `contract_contractclause`
--

DROP TABLE IF EXISTS `contract_contractclause`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `contract_contractclause` (
  `id` bigint NOT NULL AUTO_INCREMENT,
  `clause_no` varchar(20) NOT NULL,
  `title` varchar(200) NOT NULL,
  `content` longtext NOT NULL,
  `sort_order` int NOT NULL,
  `created_at` datetime(6) NOT NULL,
  `contract_id` bigint NOT NULL,
  PRIMARY KEY (`id`),
  KEY `contract_contractcla_contract_id_59b38f64_fk_contract_` (`contract_id`),
  CONSTRAINT `contract_contractcla_contract_id_59b38f64_fk_contract_` FOREIGN KEY (`contract_id`) REFERENCES `contract_contract` (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `contract_contractpaymentstage`
--

DROP TABLE IF EXISTS `contract_contractpaymentstage`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `contract_contractpaymentstage` (
  `id` bigint NOT NULL AUTO_INCREMENT,
  `stage_name` varchar(100) NOT NULL,
  `stage_order` int NOT NULL,
  `ratio` decimal(5,2) NOT NULL,
  `amount` decimal(15,2) DEFAULT NULL,
  `due_date` date DEFAULT NULL,
  `status` varchar(20) NOT NULL,
  `paid_date` date DEFAULT NULL,
  `paid_amount` decimal(15,2) DEFAULT NULL,
  `remark` longtext NOT NULL,
  `created_at` datetime(6) NOT NULL,
  `contract_id` bigint NOT NULL,
  PRIMARY KEY (`id`),
  KEY `contract_contractpay_contract_id_336c2dbd_fk_contract_` (`contract_id`),
  CONSTRAINT `contract_contractpay_contract_id_336c2dbd_fk_contract_` FOREIGN KEY (`contract_id`) REFERENCES `contract_contract` (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `contract_contractsupplement`
--

DROP TABLE IF EXISTS `contract_contractsupplement`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `contract_contractsupplement` (
  `id` bigint NOT NULL AUTO_INCREMENT,
  `supplement_no` varchar(50) NOT NULL,
  `supplement_type` varchar(20) NOT NULL,
  `title` varchar(300) NOT NULL,
  `content` longtext NOT NULL,
  `sign_date` date DEFAULT NULL,
  `status` varchar(20) NOT NULL,
  `created_at` datetime(6) NOT NULL,
  `contract_id` bigint NOT NULL,
  PRIMARY KEY (`id`),
  KEY `contract_contractsup_contract_id_a1e0ebc7_fk_contract_` (`contract_id`),
  CONSTRAINT `contract_contractsup_contract_id_a1e0ebc7_fk_contract_` FOREIGN KEY (`contract_id`) REFERENCES `contract_contract` (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `django_admin_log`
--

DROP TABLE IF EXISTS `django_admin_log`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `django_admin_log` (
  `id` int NOT NULL AUTO_INCREMENT,
  `action_time` datetime(6) NOT NULL,
  `object_id` longtext,
  `object_repr` varchar(200) NOT NULL,
  `action_flag` smallint unsigned NOT NULL,
  `change_message` longtext NOT NULL,
  `content_type_id` int DEFAULT NULL,
  `user_id` int NOT NULL,
  PRIMARY KEY (`id`),
  KEY `django_admin_log_content_type_id_c4bce8eb_fk_django_co` (`content_type_id`),
  KEY `django_admin_log_user_id_c564eba6_fk_auth_user_id` (`user_id`),
  CONSTRAINT `django_admin_log_content_type_id_c4bce8eb_fk_django_co` FOREIGN KEY (`content_type_id`) REFERENCES `django_content_type` (`id`),
  CONSTRAINT `django_admin_log_user_id_c564eba6_fk_auth_user_id` FOREIGN KEY (`user_id`) REFERENCES `auth_user` (`id`),
  CONSTRAINT `django_admin_log_chk_1` CHECK ((`action_flag` >= 0))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `django_content_type`
--

DROP TABLE IF EXISTS `django_content_type`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `django_content_type` (
  `id` int NOT NULL AUTO_INCREMENT,
  `app_label` varchar(100) NOT NULL,
  `model` varchar(100) NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `django_content_type_app_label_model_76bd3d3b_uniq` (`app_label`,`model`)
) ENGINE=InnoDB AUTO_INCREMENT=84 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `django_migrations`
--

DROP TABLE IF EXISTS `django_migrations`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `django_migrations` (
  `id` bigint NOT NULL AUTO_INCREMENT,
  `app` varchar(255) NOT NULL,
  `name` varchar(255) NOT NULL,
  `applied` datetime(6) NOT NULL,
  PRIMARY KEY (`id`)
) ENGINE=InnoDB AUTO_INCREMENT=85 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `django_session`
--

DROP TABLE IF EXISTS `django_session`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `django_session` (
  `session_key` varchar(40) NOT NULL,
  `session_data` longtext NOT NULL,
  `expire_date` datetime(6) NOT NULL,
  PRIMARY KEY (`session_key`),
  KEY `django_session_expire_date_a5c62663` (`expire_date`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `handling_arrivalnotice`
--

DROP TABLE IF EXISTS `handling_arrivalnotice`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `handling_arrivalnotice` (
  `id` bigint NOT NULL AUTO_INCREMENT,
  `notice_no` varchar(50) NOT NULL,
  `estimated_arrival` datetime(6) DEFAULT NULL,
  `actual_arrival` datetime(6) DEFAULT NULL,
  `cargo_weight` decimal(10,3) DEFAULT NULL,
  `status` varchar(20) NOT NULL,
  `notify_time` datetime(6) DEFAULT NULL,
  `notifier` varchar(100) NOT NULL,
  `receiver_contact` varchar(200) NOT NULL,
  `receiver_confirmed` tinyint(1) NOT NULL,
  `receiver_confirmed_at` datetime(6) DEFAULT NULL,
  `remark` longtext NOT NULL,
  `created_at` datetime(6) NOT NULL,
  `updated_at` datetime(6) NOT NULL,
  `destination_site_id` bigint NOT NULL,
  `project_id` bigint DEFAULT NULL,
  `task_id` bigint NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `notice_no` (`notice_no`),
  KEY `handling_arrivalnoti_destination_site_id_5f3ca2ad_fk_partner_s` (`destination_site_id`),
  KEY `handling_arrivalnotice_project_id_4d998650_fk_project_project_id` (`project_id`),
  KEY `handling_arrivalnoti_task_id_859943f8_fk_logistics` (`task_id`),
  CONSTRAINT `handling_arrivalnoti_destination_site_id_5f3ca2ad_fk_partner_s` FOREIGN KEY (`destination_site_id`) REFERENCES `partner_site` (`id`),
  CONSTRAINT `handling_arrivalnoti_task_id_859943f8_fk_logistics` FOREIGN KEY (`task_id`) REFERENCES `logistics_transporttask` (`id`),
  CONSTRAINT `handling_arrivalnotice_project_id_4d998650_fk_project_project_id` FOREIGN KEY (`project_id`) REFERENCES `project_project` (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `handling_goodsreceipt`
--

DROP TABLE IF EXISTS `handling_goodsreceipt`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `handling_goodsreceipt` (
  `id` bigint NOT NULL AUTO_INCREMENT,
  `receipt_no` varchar(50) NOT NULL,
  `cargo_description` varchar(500) NOT NULL,
  `declared_weight` decimal(10,3) DEFAULT NULL,
  `actual_weight` decimal(10,3) DEFAULT NULL,
  `weight_difference` decimal(10,3) DEFAULT NULL,
  `quality_check_no` varchar(50) NOT NULL,
  `status` varchar(20) NOT NULL,
  `receipt_date` date DEFAULT NULL,
  `receiver` varchar(100) NOT NULL,
  `receiver_confirmed` tinyint(1) NOT NULL,
  `receiver_confirmed_at` datetime(6) DEFAULT NULL,
  `supplier_confirmed` tinyint(1) NOT NULL,
  `dispute_reason` longtext NOT NULL,
  `remark` longtext NOT NULL,
  `created_at` datetime(6) NOT NULL,
  `updated_at` datetime(6) NOT NULL,
  `project_id` bigint DEFAULT NULL,
  `unloading_plan_id` bigint DEFAULT NULL,
  `task_id` bigint DEFAULT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `receipt_no` (`receipt_no`),
  UNIQUE KEY `task_id` (`task_id`),
  KEY `handling_goodsreceipt_project_id_0b652c20_fk_project_project_id` (`project_id`),
  KEY `handling_goodsreceip_unloading_plan_id_4ca78180_fk_handling_` (`unloading_plan_id`),
  CONSTRAINT `handling_goodsreceip_task_id_cf80aadc_fk_logistics` FOREIGN KEY (`task_id`) REFERENCES `logistics_transporttask` (`id`),
  CONSTRAINT `handling_goodsreceip_unloading_plan_id_4ca78180_fk_handling_` FOREIGN KEY (`unloading_plan_id`) REFERENCES `handling_unloadingplan` (`id`),
  CONSTRAINT `handling_goodsreceipt_project_id_0b652c20_fk_project_project_id` FOREIGN KEY (`project_id`) REFERENCES `project_project` (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `handling_handlingexception`
--

DROP TABLE IF EXISTS `handling_handlingexception`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `handling_handlingexception` (
  `id` bigint NOT NULL AUTO_INCREMENT,
  `exception_no` varchar(50) NOT NULL,
  `exception_type` varchar(20) NOT NULL,
  `handling_type` varchar(20) NOT NULL,
  `description` longtext NOT NULL,
  `severity` varchar(10) NOT NULL,
  `status` varchar(20) NOT NULL,
  `handler` varchar(100) NOT NULL,
  `handled_at` datetime(6) DEFAULT NULL,
  `resolution` longtext NOT NULL,
  `scene_photos` json NOT NULL,
  `created_at` datetime(6) NOT NULL,
  `project_id` bigint NOT NULL,
  `reporter` varchar(100) NOT NULL,
  `task_id` bigint DEFAULT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `exception_no` (`exception_no`),
  KEY `handling_handlingexc_project_id_3b044e45_fk_project_p` (`project_id`),
  KEY `handling_handlingexc_task_id_ef89d7ab_fk_logistics` (`task_id`),
  CONSTRAINT `handling_handlingexc_project_id_3b044e45_fk_project_p` FOREIGN KEY (`project_id`) REFERENCES `project_project` (`id`),
  CONSTRAINT `handling_handlingexc_task_id_ef89d7ab_fk_logistics` FOREIGN KEY (`task_id`) REFERENCES `logistics_transporttask` (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `handling_loadingplan`
--

DROP TABLE IF EXISTS `handling_loadingplan`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `handling_loadingplan` (
  `id` bigint NOT NULL AUTO_INCREMENT,
  `plan_no` varchar(50) NOT NULL,
  `planned_date` date DEFAULT NULL,
  `actual_date` date DEFAULT NULL,
  `cargo_description` varchar(500) NOT NULL,
  `planned_weight` decimal(10,3) DEFAULT NULL,
  `actual_weight` decimal(10,3) DEFAULT NULL,
  `vehicle_plate` varchar(20) NOT NULL,
  `status` varchar(20) NOT NULL,
  `loading_start` datetime(6) DEFAULT NULL,
  `loading_end` datetime(6) DEFAULT NULL,
  `signer` varchar(100) NOT NULL,
  `remark` longtext NOT NULL,
  `created_at` datetime(6) NOT NULL,
  `updated_at` datetime(6) NOT NULL,
  `origin_site_id` bigint NOT NULL,
  `project_id` bigint DEFAULT NULL,
  `task_id` bigint DEFAULT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `plan_no` (`plan_no`),
  UNIQUE KEY `task_id` (`task_id`),
  KEY `handling_loadingplan_origin_site_id_9a6bdb1b_fk_partner_site_id` (`origin_site_id`),
  KEY `handling_loadingplan_project_id_e702c70b_fk_project_project_id` (`project_id`),
  CONSTRAINT `handling_loadingplan_origin_site_id_9a6bdb1b_fk_partner_site_id` FOREIGN KEY (`origin_site_id`) REFERENCES `partner_site` (`id`),
  CONSTRAINT `handling_loadingplan_project_id_e702c70b_fk_project_project_id` FOREIGN KEY (`project_id`) REFERENCES `project_project` (`id`),
  CONSTRAINT `handling_loadingplan_task_id_db3e0e04_fk_logistics` FOREIGN KEY (`task_id`) REFERENCES `logistics_transporttask` (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `handling_unloadingcondition`
--

DROP TABLE IF EXISTS `handling_unloadingcondition`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `handling_unloadingcondition` (
  `id` bigint NOT NULL AUTO_INCREMENT,
  `check_item` varchar(100) NOT NULL,
  `check_result` varchar(20) NOT NULL,
  `check_value` varchar(200) NOT NULL,
  `standard` varchar(200) NOT NULL,
  `checker` varchar(100) NOT NULL,
  `checked_at` datetime(6) DEFAULT NULL,
  `remark` longtext NOT NULL,
  `notice_id` bigint NOT NULL,
  PRIMARY KEY (`id`),
  KEY `handling_unloadingco_notice_id_cbe7a973_fk_handling_` (`notice_id`),
  CONSTRAINT `handling_unloadingco_notice_id_cbe7a973_fk_handling_` FOREIGN KEY (`notice_id`) REFERENCES `handling_arrivalnotice` (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `handling_unloadingplan`
--

DROP TABLE IF EXISTS `handling_unloadingplan`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `handling_unloadingplan` (
  `id` bigint NOT NULL AUTO_INCREMENT,
  `plan_no` varchar(50) NOT NULL,
  `planned_date` date DEFAULT NULL,
  `actual_date` date DEFAULT NULL,
  `cargo_description` varchar(500) NOT NULL,
  `planned_weight` decimal(10,3) DEFAULT NULL,
  `actual_weight` decimal(10,3) DEFAULT NULL,
  `vehicle_plate` varchar(20) NOT NULL,
  `status` varchar(20) NOT NULL,
  `unloading_start` datetime(6) DEFAULT NULL,
  `unloading_end` datetime(6) DEFAULT NULL,
  `receiver_signer` varchar(100) NOT NULL,
  `site_signer` varchar(100) NOT NULL,
  `quality_check_no` varchar(50) NOT NULL,
  `remark` longtext NOT NULL,
  `created_at` datetime(6) NOT NULL,
  `updated_at` datetime(6) NOT NULL,
  `arrival_notice_id` bigint DEFAULT NULL,
  `destination_site_id` bigint NOT NULL,
  `project_id` bigint DEFAULT NULL,
  `scene_photos` json NOT NULL DEFAULT (_utf8mb4'[]'),
  `task_id` bigint DEFAULT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `plan_no` (`plan_no`),
  UNIQUE KEY `task_id` (`task_id`),
  KEY `handling_unloadingpl_arrival_notice_id_9c689717_fk_handling_` (`arrival_notice_id`),
  KEY `handling_unloadingpl_destination_site_id_eacb1476_fk_partner_s` (`destination_site_id`),
  KEY `handling_unloadingplan_project_id_ba6ea60e_fk_project_project_id` (`project_id`),
  CONSTRAINT `handling_unloadingpl_arrival_notice_id_9c689717_fk_handling_` FOREIGN KEY (`arrival_notice_id`) REFERENCES `handling_arrivalnotice` (`id`),
  CONSTRAINT `handling_unloadingpl_destination_site_id_eacb1476_fk_partner_s` FOREIGN KEY (`destination_site_id`) REFERENCES `partner_site` (`id`),
  CONSTRAINT `handling_unloadingpl_task_id_86de5175_fk_logistics` FOREIGN KEY (`task_id`) REFERENCES `logistics_transporttask` (`id`),
  CONSTRAINT `handling_unloadingplan_project_id_ba6ea60e_fk_project_project_id` FOREIGN KEY (`project_id`) REFERENCES `project_project` (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `logistics_arrivalplan`
--

DROP TABLE IF EXISTS `logistics_arrivalplan`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `logistics_arrivalplan` (
  `id` bigint NOT NULL AUTO_INCREMENT,
  `plan_no` varchar(50) NOT NULL,
  `destination_station` varchar(100) NOT NULL,
  `wagon_count` int DEFAULT NULL,
  `planned_arrival_date` date DEFAULT NULL,
  `actual_arrival_date` date DEFAULT NULL,
  `status` varchar(20) NOT NULL,
  `notify_receiver` tinyint(1) NOT NULL,
  `receiver_contact` varchar(200) NOT NULL,
  `unloading_supervisor` varchar(100) NOT NULL,
  `remark` longtext NOT NULL,
  `created_at` datetime(6) NOT NULL,
  `updated_at` datetime(6) NOT NULL,
  `project_id` bigint DEFAULT NULL,
  `railway_plan_id` bigint DEFAULT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `plan_no` (`plan_no`),
  KEY `logistics_arrivalplan_project_id_a6e6b907_fk_project_project_id` (`project_id`),
  KEY `logistics_arrivalpla_railway_plan_id_520d9378_fk_logistics` (`railway_plan_id`),
  CONSTRAINT `logistics_arrivalpla_railway_plan_id_520d9378_fk_logistics` FOREIGN KEY (`railway_plan_id`) REFERENCES `logistics_railwayplan` (`id`),
  CONSTRAINT `logistics_arrivalplan_project_id_a6e6b907_fk_project_project_id` FOREIGN KEY (`project_id`) REFERENCES `project_project` (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `logistics_handlingrecord`
--

DROP TABLE IF EXISTS `logistics_handlingrecord`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `logistics_handlingrecord` (
  `id` bigint NOT NULL AUTO_INCREMENT,
  `handling_type` varchar(20) NOT NULL,
  `operator_name` varchar(100) NOT NULL,
  `supervisor_name` varchar(100) NOT NULL,
  `cargo_details` longtext NOT NULL,
  `quantity` decimal(15,3) DEFAULT NULL,
  `weight` decimal(10,3) DEFAULT NULL,
  `has_exception` tinyint(1) NOT NULL,
  `exception_desc` longtext NOT NULL,
  `start_at` datetime(6) DEFAULT NULL,
  `finished_at` datetime(6) DEFAULT NULL,
  `signer_name` varchar(100) NOT NULL,
  `signed_at` datetime(6) DEFAULT NULL,
  `created_at` datetime(6) NOT NULL,
  `site_id` bigint NOT NULL,
  `task_id` bigint NOT NULL,
  PRIMARY KEY (`id`),
  KEY `logistics_handlingrecord_site_id_f64c60e5_fk_partner_site_id` (`site_id`),
  KEY `logistics_handlingre_task_id_89a230af_fk_logistics` (`task_id`),
  CONSTRAINT `logistics_handlingre_task_id_89a230af_fk_logistics` FOREIGN KEY (`task_id`) REFERENCES `logistics_transporttask` (`id`),
  CONSTRAINT `logistics_handlingrecord_site_id_f64c60e5_fk_partner_site_id` FOREIGN KEY (`site_id`) REFERENCES `partner_site` (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `logistics_railwayplan`
--

DROP TABLE IF EXISTS `logistics_railwayplan`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `logistics_railwayplan` (
  `id` bigint NOT NULL AUTO_INCREMENT,
  `plan_no` varchar(50) NOT NULL,
  `origin_station` varchar(100) NOT NULL,
  `destination_station` varchar(100) NOT NULL,
  `cargo_type` varchar(100) NOT NULL,
  `wagon_count` int DEFAULT NULL,
  `wagon_type` varchar(50) NOT NULL,
  `planned_ship_date` date DEFAULT NULL,
  `actual_ship_date` date DEFAULT NULL,
  `status` varchar(20) NOT NULL,
  `applicant` varchar(100) NOT NULL,
  `approver` varchar(100) NOT NULL,
  `approved_at` datetime(6) DEFAULT NULL,
  `railway_bill_no` varchar(50) NOT NULL,
  `remark` longtext NOT NULL,
  `created_at` datetime(6) NOT NULL,
  `updated_at` datetime(6) NOT NULL,
  `contract_id` bigint DEFAULT NULL,
  `project_id` bigint DEFAULT NULL,
  `train_group_id` bigint DEFAULT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `plan_no` (`plan_no`),
  KEY `logistics_railwaypla_contract_id_82db2a20_fk_contract_` (`contract_id`),
  KEY `logistics_railwayplan_project_id_35749b0f_fk_project_project_id` (`project_id`),
  KEY `logistics_railwaypla_train_group_id_33a233bd_fk_project_t` (`train_group_id`),
  CONSTRAINT `logistics_railwaypla_contract_id_82db2a20_fk_contract_` FOREIGN KEY (`contract_id`) REFERENCES `contract_contract` (`id`),
  CONSTRAINT `logistics_railwaypla_train_group_id_33a233bd_fk_project_t` FOREIGN KEY (`train_group_id`) REFERENCES `project_traingroup` (`id`),
  CONSTRAINT `logistics_railwayplan_project_id_35749b0f_fk_project_project_id` FOREIGN KEY (`project_id`) REFERENCES `project_project` (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `logistics_transportexception`
--

DROP TABLE IF EXISTS `logistics_transportexception`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `logistics_transportexception` (
  `id` bigint NOT NULL AUTO_INCREMENT,
  `exception_no` varchar(50) NOT NULL,
  `exception_type` varchar(30) NOT NULL,
  `severity` varchar(10) NOT NULL,
  `description` longtext NOT NULL,
  `occurrence_time` datetime(6) DEFAULT NULL,
  `location` varchar(200) NOT NULL,
  `status` varchar(20) NOT NULL,
  `reporter` varchar(100) NOT NULL,
  `handler` varchar(100) NOT NULL,
  `resolved_at` datetime(6) DEFAULT NULL,
  `resolution` longtext NOT NULL,
  `remark` longtext NOT NULL,
  `created_at` datetime(6) NOT NULL,
  `updated_at` datetime(6) NOT NULL,
  `project_id` bigint DEFAULT NULL,
  `task_id` bigint DEFAULT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `exception_no` (`exception_no`),
  KEY `logistics_transporte_project_id_18de9313_fk_project_p` (`project_id`),
  KEY `logistics_transporte_task_id_b8be722e_fk_logistics` (`task_id`),
  CONSTRAINT `logistics_transporte_project_id_18de9313_fk_project_p` FOREIGN KEY (`project_id`) REFERENCES `project_project` (`id`),
  CONSTRAINT `logistics_transporte_task_id_b8be722e_fk_logistics` FOREIGN KEY (`task_id`) REFERENCES `logistics_transporttask` (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `logistics_transporttask`
--

DROP TABLE IF EXISTS `logistics_transporttask`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `logistics_transporttask` (
  `id` bigint NOT NULL AUTO_INCREMENT,
  `task_no` varchar(50) NOT NULL,
  `cargo_description` varchar(500) NOT NULL,
  `cargo_weight` decimal(10,3) DEFAULT NULL,
  `cargo_quantity` decimal(15,3) DEFAULT NULL,
  `status` varchar(20) NOT NULL,
  `loading_start_at` datetime(6) DEFAULT NULL,
  `loading_finished_at` datetime(6) DEFAULT NULL,
  `depart_at` datetime(6) DEFAULT NULL,
  `arrive_at` datetime(6) DEFAULT NULL,
  `unloading_finished_at` datetime(6) DEFAULT NULL,
  `completed_at` datetime(6) DEFAULT NULL,
  `loading_signer` varchar(100) NOT NULL,
  `unloading_signer` varchar(100) NOT NULL,
  `remark` longtext NOT NULL,
  `created_at` datetime(6) NOT NULL,
  `updated_at` datetime(6) NOT NULL,
  `contract_id` bigint DEFAULT NULL,
  `destination_site_id` bigint NOT NULL,
  `driver_id` bigint DEFAULT NULL,
  `escort_id` bigint DEFAULT NULL,
  `origin_site_id` bigint NOT NULL,
  `vehicle_id` bigint DEFAULT NULL,
  `project_id` bigint DEFAULT NULL,
  `actual_arrival_time` datetime(6) DEFAULT NULL,
  `actual_departure_time` datetime(6) DEFAULT NULL,
  `exception_flag` varchar(1) NOT NULL,
  `load_place` varchar(200) NOT NULL,
  `planned_arrival_time` datetime(6) DEFAULT NULL,
  `planned_departure_time` datetime(6) DEFAULT NULL,
  `unload_place` varchar(200) NOT NULL,
  `request_sequence` int unsigned DEFAULT NULL,
  `source_request_id` bigint DEFAULT NULL,
  `status_before_exception` varchar(20) NOT NULL,
  `train_group_id` bigint DEFAULT NULL,
  `transport_mode` varchar(20) NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `task_no` (`task_no`),
  UNIQUE KEY `uniq_transport_request_sequence` (`source_request_id`,`request_sequence`),
  KEY `logistics_transportt_destination_site_id_47bee750_fk_partner_s` (`destination_site_id`),
  KEY `logistics_transporttask_escort_id_362af8c0_fk_partner_escort_id` (`escort_id`),
  KEY `logistics_transportt_origin_site_id_3dec22db_fk_partner_s` (`origin_site_id`),
  KEY `logistics_transportt_project_id_f41781a9_fk_project_p` (`project_id`),
  KEY `logistics_transportt_contract_id_0da4400c_fk_contract_` (`contract_id`),
  KEY `logistics_transporttask_driver_id_1aa2f947_fk_partner_driver_id` (`driver_id`),
  KEY `logistics_transportt_vehicle_id_c46ddc8d_fk_partner_v` (`vehicle_id`),
  KEY `logistics_transportt_train_group_id_6d4d1abc_fk_project_t` (`train_group_id`),
  CONSTRAINT `logistics_transportt_contract_id_0da4400c_fk_contract_` FOREIGN KEY (`contract_id`) REFERENCES `contract_contract` (`id`),
  CONSTRAINT `logistics_transportt_destination_site_id_47bee750_fk_partner_s` FOREIGN KEY (`destination_site_id`) REFERENCES `partner_site` (`id`),
  CONSTRAINT `logistics_transportt_origin_site_id_3dec22db_fk_partner_s` FOREIGN KEY (`origin_site_id`) REFERENCES `partner_site` (`id`),
  CONSTRAINT `logistics_transportt_project_id_f41781a9_fk_project_p` FOREIGN KEY (`project_id`) REFERENCES `project_project` (`id`),
  CONSTRAINT `logistics_transportt_source_request_id_6113a844_fk_logistics` FOREIGN KEY (`source_request_id`) REFERENCES `logistics_vehiclerequest` (`id`),
  CONSTRAINT `logistics_transportt_train_group_id_6d4d1abc_fk_project_t` FOREIGN KEY (`train_group_id`) REFERENCES `project_traingroup` (`id`),
  CONSTRAINT `logistics_transportt_vehicle_id_c46ddc8d_fk_partner_v` FOREIGN KEY (`vehicle_id`) REFERENCES `partner_vehicle` (`id`),
  CONSTRAINT `logistics_transporttask_driver_id_1aa2f947_fk_partner_driver_id` FOREIGN KEY (`driver_id`) REFERENCES `partner_driver` (`id`),
  CONSTRAINT `logistics_transporttask_escort_id_362af8c0_fk_partner_escort_id` FOREIGN KEY (`escort_id`) REFERENCES `partner_escort` (`id`),
  CONSTRAINT `logistics_transporttask_chk_1` CHECK ((`request_sequence` >= 0))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `logistics_vehiclerequest`
--

DROP TABLE IF EXISTS `logistics_vehiclerequest`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `logistics_vehiclerequest` (
  `id` bigint NOT NULL AUTO_INCREMENT,
  `request_no` varchar(50) NOT NULL,
  `request_type` varchar(20) NOT NULL,
  `cargo_description` varchar(500) NOT NULL,
  `cargo_weight` decimal(10,3) DEFAULT NULL,
  `pickup_address` varchar(200) NOT NULL,
  `delivery_address` varchar(200) NOT NULL,
  `required_date` date DEFAULT NULL,
  `vehicle_requirement` varchar(200) NOT NULL,
  `status` varchar(20) NOT NULL,
  `applicant` varchar(100) NOT NULL,
  `submitted_at` datetime(6) DEFAULT NULL,
  `approver` varchar(100) NOT NULL,
  `approved_at` datetime(6) DEFAULT NULL,
  `approval_remark` longtext NOT NULL,
  `remark` longtext NOT NULL,
  `created_at` datetime(6) NOT NULL,
  `updated_at` datetime(6) NOT NULL,
  `contract_id` bigint DEFAULT NULL,
  `project_id` bigint DEFAULT NULL,
  `arrival_plan_id` bigint DEFAULT NULL,
  `requested_trip_count` int unsigned NOT NULL,
  `train_group_id` bigint DEFAULT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `request_no` (`request_no`),
  KEY `logistics_vehiclereq_contract_id_8bb4a4dc_fk_contract_` (`contract_id`),
  KEY `logistics_vehiclereq_project_id_7516651e_fk_project_p` (`project_id`),
  KEY `logistics_vehiclereq_arrival_plan_id_c9da88f0_fk_logistics` (`arrival_plan_id`),
  KEY `logistics_vehiclereq_train_group_id_804dc737_fk_project_t` (`train_group_id`),
  CONSTRAINT `logistics_vehiclereq_arrival_plan_id_c9da88f0_fk_logistics` FOREIGN KEY (`arrival_plan_id`) REFERENCES `logistics_arrivalplan` (`id`),
  CONSTRAINT `logistics_vehiclereq_contract_id_8bb4a4dc_fk_contract_` FOREIGN KEY (`contract_id`) REFERENCES `contract_contract` (`id`),
  CONSTRAINT `logistics_vehiclereq_project_id_7516651e_fk_project_p` FOREIGN KEY (`project_id`) REFERENCES `project_project` (`id`),
  CONSTRAINT `logistics_vehiclereq_train_group_id_804dc737_fk_project_t` FOREIGN KEY (`train_group_id`) REFERENCES `project_traingroup` (`id`),
  CONSTRAINT `logistics_vehiclerequest_chk_1` CHECK ((`requested_trip_count` >= 0))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `partner_driver`
--

DROP TABLE IF EXISTS `partner_driver`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `partner_driver` (
  `id` bigint NOT NULL AUTO_INCREMENT,
  `name` varchar(100) NOT NULL,
  `id_card_no` varchar(20) NOT NULL,
  `phone` varchar(30) NOT NULL,
  `license_no` varchar(30) NOT NULL,
  `is_active` tinyint(1) NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `id_card_no` (`id_card_no`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `partner_escort`
--

DROP TABLE IF EXISTS `partner_escort`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `partner_escort` (
  `id` bigint NOT NULL AUTO_INCREMENT,
  `name` varchar(100) NOT NULL,
  `id_card_no` varchar(20) NOT NULL,
  `phone` varchar(30) NOT NULL,
  `is_active` tinyint(1) NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `id_card_no` (`id_card_no`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `partner_partner`
--

DROP TABLE IF EXISTS `partner_partner`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `partner_partner` (
  `id` bigint NOT NULL AUTO_INCREMENT,
  `code` varchar(50) NOT NULL,
  `name` varchar(200) NOT NULL,
  `partner_type` varchar(100) NOT NULL,
  `contact_person` varchar(100) NOT NULL,
  `phone` varchar(30) NOT NULL,
  `address` varchar(500) NOT NULL,
  `business_license_no` varchar(50) NOT NULL,
  `tax_no` varchar(50) NOT NULL,
  `bank_name` varchar(100) NOT NULL,
  `bank_account` varchar(50) NOT NULL,
  `vehicle_count` int NOT NULL,
  `remark` longtext NOT NULL,
  `is_active` tinyint(1) NOT NULL,
  `created_at` datetime(6) NOT NULL,
  `short_name` varchar(100) NOT NULL,
  `credit_limit` decimal(14,2) NOT NULL,
  `qualification_status` varchar(20) NOT NULL,
  `region` varchar(100) NOT NULL,
  `settlement_method` varchar(50) NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `code` (`code`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `partner_site`
--

DROP TABLE IF EXISTS `partner_site`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `partner_site` (
  `id` bigint NOT NULL AUTO_INCREMENT,
  `name` varchar(200) NOT NULL,
  `site_type` varchar(20) NOT NULL,
  `address` varchar(500) NOT NULL,
  `contact` varchar(100) NOT NULL,
  `phone` varchar(30) NOT NULL,
  `remark` longtext NOT NULL,
  PRIMARY KEY (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `partner_vehicle`
--

DROP TABLE IF EXISTS `partner_vehicle`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `partner_vehicle` (
  `id` bigint NOT NULL AUTO_INCREMENT,
  `plate_no` varchar(20) NOT NULL,
  `vehicle_type` varchar(50) NOT NULL,
  `capacity` decimal(10,2) NOT NULL,
  `is_active` tinyint(1) NOT NULL,
  `driver_id` bigint DEFAULT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `plate_no` (`plate_no`),
  KEY `partner_vehicle_driver_id_8b734e7f_fk_partner_driver_id` (`driver_id`),
  CONSTRAINT `partner_vehicle_driver_id_8b734e7f_fk_partner_driver_id` FOREIGN KEY (`driver_id`) REFERENCES `partner_driver` (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `payment_contractfinalsettlement`
--

DROP TABLE IF EXISTS `payment_contractfinalsettlement`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `payment_contractfinalsettlement` (
  `id` bigint NOT NULL AUTO_INCREMENT,
  `settlement_no` varchar(50) NOT NULL,
  `contract_amount` decimal(15,2) NOT NULL,
  `received_amount` decimal(15,2) NOT NULL,
  `paid_amount` decimal(15,2) NOT NULL,
  `final_amount` decimal(15,2) NOT NULL,
  `status` varchar(20) NOT NULL,
  `remark` longtext NOT NULL,
  `created_at` datetime(6) NOT NULL,
  `updated_at` datetime(6) NOT NULL,
  `contract_id` bigint NOT NULL,
  `project_id` bigint NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `settlement_no` (`settlement_no`),
  UNIQUE KEY `uniq_contract_final_project_contract` (`project_id`,`contract_id`),
  KEY `payment_contractfina_contract_id_f2e606f8_fk_contract_` (`contract_id`),
  CONSTRAINT `payment_contractfina_contract_id_f2e606f8_fk_contract_` FOREIGN KEY (`contract_id`) REFERENCES `contract_contract` (`id`),
  CONSTRAINT `payment_contractfina_project_id_13896405_fk_project_p` FOREIGN KEY (`project_id`) REFERENCES `project_project` (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `payment_finalsettlement`
--

DROP TABLE IF EXISTS `payment_finalsettlement`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `payment_finalsettlement` (
  `id` bigint NOT NULL AUTO_INCREMENT,
  `settlement_no` varchar(50) NOT NULL,
  `contract_amount` decimal(15,2) NOT NULL,
  `received_amount` decimal(15,2) NOT NULL,
  `paid_amount` decimal(15,2) NOT NULL,
  `final_amount` decimal(15,2) NOT NULL,
  `status` varchar(20) NOT NULL,
  `remark` longtext NOT NULL,
  `created_at` datetime(6) NOT NULL,
  `updated_at` datetime(6) NOT NULL,
  `project_id` bigint NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `settlement_no` (`settlement_no`),
  UNIQUE KEY `project_id` (`project_id`),
  CONSTRAINT `payment_finalsettlem_project_id_31645372_fk_project_p` FOREIGN KEY (`project_id`) REFERENCES `project_project` (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `payment_paymentrecord`
--

DROP TABLE IF EXISTS `payment_paymentrecord`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `payment_paymentrecord` (
  `id` bigint NOT NULL AUTO_INCREMENT,
  `payment_no` varchar(50) NOT NULL,
  `amount` decimal(15,2) NOT NULL,
  `payment_date` date DEFAULT NULL,
  `payment_method` varchar(30) NOT NULL,
  `voucher_no` varchar(50) NOT NULL,
  `payer_account` varchar(50) NOT NULL,
  `payer_bank` varchar(100) NOT NULL,
  `remark` longtext NOT NULL,
  `creator` varchar(100) NOT NULL,
  `created_at` datetime(6) NOT NULL,
  `partner_id` bigint DEFAULT NULL,
  `project_id` bigint DEFAULT NULL,
  `request_id` bigint DEFAULT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `payment_no` (`payment_no`),
  KEY `payment_paymentrecord_partner_id_15e3cf02_fk_partner_partner_id` (`partner_id`),
  KEY `payment_paymentrecord_project_id_a16bfc67_fk_project_project_id` (`project_id`),
  KEY `payment_paymentrecor_request_id_da557f9f_fk_payment_p` (`request_id`),
  CONSTRAINT `payment_paymentrecor_request_id_da557f9f_fk_payment_p` FOREIGN KEY (`request_id`) REFERENCES `payment_paymentrequest` (`id`),
  CONSTRAINT `payment_paymentrecord_partner_id_15e3cf02_fk_partner_partner_id` FOREIGN KEY (`partner_id`) REFERENCES `partner_partner` (`id`),
  CONSTRAINT `payment_paymentrecord_project_id_a16bfc67_fk_project_project_id` FOREIGN KEY (`project_id`) REFERENCES `project_project` (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `payment_paymentrequest`
--

DROP TABLE IF EXISTS `payment_paymentrequest`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `payment_paymentrequest` (
  `id` bigint NOT NULL AUTO_INCREMENT,
  `request_no` varchar(50) NOT NULL,
  `payment_type` varchar(20) NOT NULL,
  `amount` decimal(15,2) NOT NULL,
  `purpose` varchar(200) NOT NULL,
  `bank_account` varchar(50) NOT NULL,
  `bank_name` varchar(100) NOT NULL,
  `status` varchar(20) NOT NULL,
  `applicant` varchar(100) NOT NULL,
  `applied_at` datetime(6) DEFAULT NULL,
  `approver` varchar(100) NOT NULL,
  `approved_at` datetime(6) DEFAULT NULL,
  `approval_remark` longtext NOT NULL,
  `remark` longtext NOT NULL,
  `created_at` datetime(6) NOT NULL,
  `updated_at` datetime(6) NOT NULL,
  `partner_id` bigint NOT NULL,
  `project_id` bigint DEFAULT NULL,
  `actual_pay_date` date DEFAULT NULL,
  `bank_flow_no` varchar(50) NOT NULL,
  `estimated_amount` decimal(12,2) DEFAULT NULL,
  `plan_pay_date` date DEFAULT NULL,
  `ratio` decimal(5,2) DEFAULT NULL,
  `contract_id` bigint DEFAULT NULL,
  `payment_stage_id` bigint DEFAULT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `request_no` (`request_no`),
  KEY `payment_paymentrequest_partner_id_9904801d_fk_partner_partner_id` (`partner_id`),
  KEY `payment_paymentrequest_project_id_c6f5d932_fk_project_project_id` (`project_id`),
  KEY `payment_paymentreque_contract_id_0ac599ca_fk_contract_` (`contract_id`),
  KEY `payment_paymentreque_payment_stage_id_dd4de008_fk_contract_` (`payment_stage_id`),
  CONSTRAINT `payment_paymentreque_contract_id_0ac599ca_fk_contract_` FOREIGN KEY (`contract_id`) REFERENCES `contract_contract` (`id`),
  CONSTRAINT `payment_paymentreque_payment_stage_id_dd4de008_fk_contract_` FOREIGN KEY (`payment_stage_id`) REFERENCES `contract_contractpaymentstage` (`id`),
  CONSTRAINT `payment_paymentrequest_partner_id_9904801d_fk_partner_partner_id` FOREIGN KEY (`partner_id`) REFERENCES `partner_partner` (`id`),
  CONSTRAINT `payment_paymentrequest_project_id_c6f5d932_fk_project_project_id` FOREIGN KEY (`project_id`) REFERENCES `project_project` (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `payment_receivablerecord`
--

DROP TABLE IF EXISTS `payment_receivablerecord`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `payment_receivablerecord` (
  `id` bigint NOT NULL AUTO_INCREMENT,
  `receive_no` varchar(50) NOT NULL,
  `amount` decimal(15,2) NOT NULL,
  `receive_date` date NOT NULL,
  `payment_method` varchar(30) NOT NULL,
  `voucher_no` varchar(50) NOT NULL,
  `receiver_account` varchar(50) NOT NULL,
  `receiver_bank` varchar(100) NOT NULL,
  `remark` longtext NOT NULL,
  `creator` varchar(100) NOT NULL,
  `created_at` datetime(6) NOT NULL,
  `partner_id` bigint NOT NULL,
  `project_id` bigint DEFAULT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `receive_no` (`receive_no`),
  KEY `payment_receivablere_partner_id_33d28c7a_fk_partner_p` (`partner_id`),
  KEY `payment_receivablere_project_id_9d0af8a0_fk_project_p` (`project_id`),
  CONSTRAINT `payment_receivablere_partner_id_33d28c7a_fk_partner_p` FOREIGN KEY (`partner_id`) REFERENCES `partner_partner` (`id`),
  CONSTRAINT `payment_receivablere_project_id_9d0af8a0_fk_project_p` FOREIGN KEY (`project_id`) REFERENCES `project_project` (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `project_project`
--

DROP TABLE IF EXISTS `project_project`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `project_project` (
  `id` bigint NOT NULL AUTO_INCREMENT,
  `project_no` varchar(50) NOT NULL,
  `project_name` varchar(300) NOT NULL,
  `status` varchar(20) NOT NULL,
  `start_date` date DEFAULT NULL,
  `end_date` date DEFAULT NULL,
  `remark` longtext NOT NULL,
  `created_at` datetime(6) NOT NULL,
  `updated_at` datetime(6) NOT NULL,
  `is_three_train_batch` tinyint(1) NOT NULL,
  `plan_arrival_date` date DEFAULT NULL,
  `plan_departure_date` date DEFAULT NULL,
  `plan_unload_date` date DEFAULT NULL,
  `purchase_contract_id` bigint DEFAULT NULL,
  `receiver_partner_id` bigint DEFAULT NULL,
  `sale_contract_id` bigint DEFAULT NULL,
  `train_group_count` int NOT NULL,
  `status_before_exception` varchar(30) NOT NULL,
  `actual_archive_time` datetime(6) DEFAULT NULL,
  `actual_arrival_time` datetime(6) DEFAULT NULL,
  `actual_departure_time` datetime(6) DEFAULT NULL,
  `actual_quality_time` datetime(6) DEFAULT NULL,
  `actual_settlement_time` datetime(6) DEFAULT NULL,
  `actual_unload_finish_time` datetime(6) DEFAULT NULL,
  `actual_unload_start_time` datetime(6) DEFAULT NULL,
  `actual_weighing_time` datetime(6) DEFAULT NULL,
  `unload_place` varchar(200) NOT NULL,
  `arrival_station_id` bigint DEFAULT NULL,
  `actual_qty` decimal(10,3) DEFAULT NULL,
  `trade_chain_id` bigint DEFAULT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `project_no` (`project_no`),
  KEY `project_project_purchase_contract_id_3cf6d9d8_fk_contract_` (`purchase_contract_id`),
  KEY `project_project_receiver_partner_id_0990e540_fk_partner_p` (`receiver_partner_id`),
  KEY `project_project_sale_contract_id_73e7898e_fk_contract_` (`sale_contract_id`),
  KEY `project_project_arrival_station_id_c1457e30_fk_partner_site_id` (`arrival_station_id`),
  KEY `project_project_trade_chain_id_4da85652_fk_project_tradechain_id` (`trade_chain_id`),
  CONSTRAINT `project_project_arrival_station_id_c1457e30_fk_partner_site_id` FOREIGN KEY (`arrival_station_id`) REFERENCES `partner_site` (`id`),
  CONSTRAINT `project_project_purchase_contract_id_3cf6d9d8_fk_contract_` FOREIGN KEY (`purchase_contract_id`) REFERENCES `contract_contract` (`id`),
  CONSTRAINT `project_project_receiver_partner_id_0990e540_fk_partner_p` FOREIGN KEY (`receiver_partner_id`) REFERENCES `partner_partner` (`id`),
  CONSTRAINT `project_project_sale_contract_id_73e7898e_fk_contract_` FOREIGN KEY (`sale_contract_id`) REFERENCES `contract_contract` (`id`),
  CONSTRAINT `project_project_trade_chain_id_4da85652_fk_project_tradechain_id` FOREIGN KEY (`trade_chain_id`) REFERENCES `project_tradechain` (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `project_projectcontract`
--

DROP TABLE IF EXISTS `project_projectcontract`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `project_projectcontract` (
  `id` bigint NOT NULL AUTO_INCREMENT,
  `role` varchar(30) NOT NULL,
  `planned_qty` decimal(12,3) DEFAULT NULL,
  `planned_amount` decimal(15,2) DEFAULT NULL,
  `is_primary` tinyint(1) NOT NULL,
  `source` varchar(30) NOT NULL,
  `remark` longtext NOT NULL,
  `created_at` datetime(6) NOT NULL,
  `contract_id` bigint NOT NULL,
  `project_id` bigint NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `uniq_project_contract` (`project_id`,`contract_id`),
  KEY `project_projectcontr_contract_id_d13b3401_fk_contract_` (`contract_id`),
  CONSTRAINT `project_projectcontr_contract_id_d13b3401_fk_contract_` FOREIGN KEY (`contract_id`) REFERENCES `contract_contract` (`id`),
  CONSTRAINT `project_projectcontr_project_id_5b41a5ee_fk_project_p` FOREIGN KEY (`project_id`) REFERENCES `project_project` (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `project_projectexception`
--

DROP TABLE IF EXISTS `project_projectexception`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `project_projectexception` (
  `id` bigint NOT NULL AUTO_INCREMENT,
  `exception_no` varchar(50) NOT NULL,
  `exception_type` varchar(20) NOT NULL,
  `description` longtext NOT NULL,
  `severity` varchar(10) NOT NULL,
  `status` varchar(20) NOT NULL,
  `handler` varchar(100) NOT NULL,
  `handled_at` datetime(6) DEFAULT NULL,
  `resolution` longtext NOT NULL,
  `created_at` datetime(6) NOT NULL,
  `project_id` bigint NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `exception_no` (`exception_no`),
  KEY `project_projectexcep_project_id_7fbf4b88_fk_project_p` (`project_id`),
  CONSTRAINT `project_projectexcep_project_id_7fbf4b88_fk_project_p` FOREIGN KEY (`project_id`) REFERENCES `project_project` (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `project_projectstatushistory`
--

DROP TABLE IF EXISTS `project_projectstatushistory`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `project_projectstatushistory` (
  `id` bigint NOT NULL AUTO_INCREMENT,
  `event_type` varchar(30) NOT NULL,
  `from_status` varchar(30) NOT NULL,
  `to_status` varchar(30) NOT NULL,
  `event_time` datetime(6) NOT NULL,
  `operator` varchar(100) NOT NULL,
  `remark` longtext NOT NULL,
  `project_id` bigint NOT NULL,
  PRIMARY KEY (`id`),
  KEY `project_projectstatu_project_id_0dc611eb_fk_project_p` (`project_id`),
  CONSTRAINT `project_projectstatu_project_id_0dc611eb_fk_project_p` FOREIGN KEY (`project_id`) REFERENCES `project_project` (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `project_tradechain`
--

DROP TABLE IF EXISTS `project_tradechain`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `project_tradechain` (
  `id` bigint NOT NULL AUTO_INCREMENT,
  `chain_no` varchar(50) NOT NULL,
  `name` varchar(300) NOT NULL,
  `planned_qty` decimal(12,3) DEFAULT NULL,
  `status` varchar(20) NOT NULL,
  `remark` longtext NOT NULL,
  `created_at` datetime(6) NOT NULL,
  `updated_at` datetime(6) NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `chain_no` (`chain_no`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `project_tradechaincontract`
--

DROP TABLE IF EXISTS `project_tradechaincontract`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `project_tradechaincontract` (
  `id` bigint NOT NULL AUTO_INCREMENT,
  `role` varchar(30) NOT NULL,
  `sequence` int unsigned NOT NULL,
  `remark` longtext NOT NULL,
  `created_at` datetime(6) NOT NULL,
  `contract_id` bigint NOT NULL,
  `trade_chain_id` bigint NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `uniq_trade_chain_contract` (`trade_chain_id`,`contract_id`),
  KEY `project_tradechainco_contract_id_22960610_fk_contract_` (`contract_id`),
  CONSTRAINT `project_tradechainco_contract_id_22960610_fk_contract_` FOREIGN KEY (`contract_id`) REFERENCES `contract_contract` (`id`),
  CONSTRAINT `project_tradechainco_trade_chain_id_32c8e973_fk_project_t` FOREIGN KEY (`trade_chain_id`) REFERENCES `project_tradechain` (`id`),
  CONSTRAINT `project_tradechaincontract_chk_1` CHECK ((`sequence` >= 0))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `project_traingroup`
--

DROP TABLE IF EXISTS `project_traingroup`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `project_traingroup` (
  `id` bigint NOT NULL AUTO_INCREMENT,
  `train_group_code` varchar(50) NOT NULL,
  `train_no` varchar(10) NOT NULL,
  `planned_qty` decimal(10,3) DEFAULT NULL,
  `actual_qty` decimal(10,3) DEFAULT NULL,
  `departure_time` datetime(6) DEFAULT NULL,
  `arrival_time` datetime(6) DEFAULT NULL,
  `status` varchar(20) NOT NULL,
  `remark` longtext NOT NULL,
  `created_at` datetime(6) NOT NULL,
  `updated_at` datetime(6) NOT NULL,
  `project_id` bigint NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `train_group_code` (`train_group_code`),
  KEY `project_traingroup_project_id_652f35d7_fk_project_project_id` (`project_id`),
  CONSTRAINT `project_traingroup_project_id_652f35d7_fk_project_project_id` FOREIGN KEY (`project_id`) REFERENCES `project_project` (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `quality_inspectionrequest`
--

DROP TABLE IF EXISTS `quality_inspectionrequest`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `quality_inspectionrequest` (
  `id` bigint NOT NULL AUTO_INCREMENT,
  `request_no` varchar(50) NOT NULL,
  `request_type` varchar(20) NOT NULL,
  `sample_count` int DEFAULT NULL,
  `sample_description` varchar(500) NOT NULL,
  `testing_agency` varchar(200) NOT NULL,
  `expected_date` date DEFAULT NULL,
  `status` varchar(20) NOT NULL,
  `applicant` varchar(100) NOT NULL,
  `submitted_at` datetime(6) DEFAULT NULL,
  `approver` varchar(100) NOT NULL,
  `approved_at` datetime(6) DEFAULT NULL,
  `remark` longtext NOT NULL,
  `created_at` datetime(6) NOT NULL,
  `updated_at` datetime(6) NOT NULL,
  `project_id` bigint DEFAULT NULL,
  `train_group_id` bigint DEFAULT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `request_no` (`request_no`),
  KEY `quality_inspectionre_project_id_3b26e991_fk_project_p` (`project_id`),
  KEY `quality_inspectionre_train_group_id_fd5f2e2a_fk_project_t` (`train_group_id`),
  CONSTRAINT `quality_inspectionre_project_id_3b26e991_fk_project_p` FOREIGN KEY (`project_id`) REFERENCES `project_project` (`id`),
  CONSTRAINT `quality_inspectionre_train_group_id_fd5f2e2a_fk_project_t` FOREIGN KEY (`train_group_id`) REFERENCES `project_traingroup` (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `quality_inspectionresult`
--

DROP TABLE IF EXISTS `quality_inspectionresult`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `quality_inspectionresult` (
  `id` bigint NOT NULL AUTO_INCREMENT,
  `result_no` varchar(50) NOT NULL,
  `indicator_name` varchar(100) NOT NULL,
  `indicator_value` decimal(10,4) DEFAULT NULL,
  `indicator_unit` varchar(30) NOT NULL,
  `standard_value` varchar(100) NOT NULL,
  `standard_range_min` decimal(10,4) DEFAULT NULL,
  `standard_range_max` decimal(10,4) DEFAULT NULL,
  `is_passed` tinyint(1) DEFAULT NULL,
  `test_method` varchar(200) NOT NULL,
  `tester` varchar(100) NOT NULL,
  `tested_at` datetime(6) DEFAULT NULL,
  `status` varchar(20) NOT NULL,
  `remark` longtext NOT NULL,
  `created_at` datetime(6) NOT NULL,
  `updated_at` datetime(6) NOT NULL,
  `sample_id` bigint NOT NULL,
  `fe_content` decimal(6,4) DEFAULT NULL,
  `impurity` decimal(6,4) DEFAULT NULL,
  `is_qualified` varchar(10) NOT NULL,
  `moisture` decimal(6,4) DEFAULT NULL,
  `particle_size` varchar(100) NOT NULL,
  `phosphorus` decimal(6,4) DEFAULT NULL,
  `qc_remark` longtext NOT NULL DEFAULT (_utf8mb4''),
  `report_file_url` varchar(500) NOT NULL,
  `sulfur` decimal(6,4) DEFAULT NULL,
  `adjustment_remark` longtext NOT NULL DEFAULT (_utf8mb4''),
  `deduction_amount` decimal(12,2) DEFAULT NULL,
  `penalty_amount` decimal(12,2) DEFAULT NULL,
  `reward_amount` decimal(12,2) DEFAULT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `result_no` (`result_no`),
  KEY `quality_inspectionre_sample_id_223ddea4_fk_quality_s` (`sample_id`),
  CONSTRAINT `quality_inspectionre_sample_id_223ddea4_fk_quality_s` FOREIGN KEY (`sample_id`) REFERENCES `quality_sampleregistration` (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `quality_reportupload`
--

DROP TABLE IF EXISTS `quality_reportupload`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `quality_reportupload` (
  `id` bigint NOT NULL AUTO_INCREMENT,
  `report_no` varchar(50) NOT NULL,
  `report_type` varchar(20) NOT NULL,
  `report_title` varchar(200) NOT NULL,
  `report_date` date DEFAULT NULL,
  `file_path` varchar(500) NOT NULL,
  `file_name` varchar(200) NOT NULL,
  `issuer` varchar(200) NOT NULL,
  `status` varchar(20) NOT NULL,
  `uploader` varchar(100) NOT NULL,
  `uploaded_at` datetime(6) DEFAULT NULL,
  `reviewer` varchar(100) NOT NULL,
  `reviewed_at` datetime(6) DEFAULT NULL,
  `review_remark` longtext NOT NULL,
  `remark` longtext NOT NULL,
  `created_at` datetime(6) NOT NULL,
  `updated_at` datetime(6) NOT NULL,
  `project_id` bigint DEFAULT NULL,
  `sample_id` bigint DEFAULT NULL,
  `is_settlement_basis` tinyint(1) NOT NULL,
  `settlement_id` bigint DEFAULT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `report_no` (`report_no`),
  KEY `quality_reportupload_project_id_d88fd2fa_fk_project_project_id` (`project_id`),
  KEY `quality_reportupload_sample_id_523cf5be_fk_quality_s` (`sample_id`),
  KEY `quality_reportupload_settlement_id_b8d00802_fk_payment_f` (`settlement_id`),
  CONSTRAINT `quality_reportupload_project_id_d88fd2fa_fk_project_project_id` FOREIGN KEY (`project_id`) REFERENCES `project_project` (`id`),
  CONSTRAINT `quality_reportupload_sample_id_523cf5be_fk_quality_s` FOREIGN KEY (`sample_id`) REFERENCES `quality_sampleregistration` (`id`),
  CONSTRAINT `quality_reportupload_settlement_id_b8d00802_fk_payment_f` FOREIGN KEY (`settlement_id`) REFERENCES `payment_finalsettlement` (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `quality_sampleregistration`
--

DROP TABLE IF EXISTS `quality_sampleregistration`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `quality_sampleregistration` (
  `id` bigint NOT NULL AUTO_INCREMENT,
  `registration_no` varchar(50) NOT NULL,
  `sample_no` varchar(50) NOT NULL,
  `sample_name` varchar(200) NOT NULL,
  `sample_source` varchar(200) NOT NULL,
  `sampling_time` datetime(6) DEFAULT NULL,
  `sampling_location` varchar(200) NOT NULL,
  `sample_quantity` decimal(10,3) DEFAULT NULL,
  `sample_status` varchar(20) NOT NULL,
  `testing_lab` varchar(200) NOT NULL,
  `lab_contact` varchar(100) NOT NULL,
  `received_at` datetime(6) DEFAULT NULL,
  `remark` longtext NOT NULL,
  `created_at` datetime(6) NOT NULL,
  `updated_at` datetime(6) NOT NULL,
  `project_id` bigint DEFAULT NULL,
  `request_id` bigint DEFAULT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `registration_no` (`registration_no`),
  KEY `quality_sampleregist_project_id_b7c628dd_fk_project_p` (`project_id`),
  KEY `quality_sampleregist_request_id_986db76c_fk_quality_i` (`request_id`),
  CONSTRAINT `quality_sampleregist_project_id_b7c628dd_fk_project_p` FOREIGN KEY (`project_id`) REFERENCES `project_project` (`id`),
  CONSTRAINT `quality_sampleregist_request_id_986db76c_fk_quality_i` FOREIGN KEY (`request_id`) REFERENCES `quality_inspectionrequest` (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `report_batchprogressreport`
--

DROP TABLE IF EXISTS `report_batchprogressreport`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `report_batchprogressreport` (
  `id` bigint NOT NULL AUTO_INCREMENT,
  `progress_rate` decimal(5,2) DEFAULT NULL,
  `current_status` varchar(50) NOT NULL,
  `report_date` date NOT NULL,
  `project_id` bigint NOT NULL,
  PRIMARY KEY (`id`),
  KEY `report_batchprogress_project_id_4ec373d2_fk_project_p` (`project_id`),
  CONSTRAINT `report_batchprogress_project_id_4ec373d2_fk_project_p` FOREIGN KEY (`project_id`) REFERENCES `project_project` (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `report_contractexecutionreport`
--

DROP TABLE IF EXISTS `report_contractexecutionreport`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `report_contractexecutionreport` (
  `id` bigint NOT NULL AUTO_INCREMENT,
  `contract_no` varchar(50) NOT NULL,
  `contract_type` varchar(20) NOT NULL,
  `product_name` varchar(200) NOT NULL,
  `total_quantity` decimal(10,3) DEFAULT NULL,
  `delivered_quantity` decimal(10,3) DEFAULT NULL,
  `delivery_rate` decimal(5,2) DEFAULT NULL,
  `status` varchar(20) NOT NULL,
  `report_date` date NOT NULL,
  PRIMARY KEY (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `report_profitanalysisreport`
--

DROP TABLE IF EXISTS `report_profitanalysisreport`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `report_profitanalysisreport` (
  `id` bigint NOT NULL AUTO_INCREMENT,
  `purchase_amount` decimal(15,2) DEFAULT NULL,
  `sales_amount` decimal(15,2) DEFAULT NULL,
  `purchase_tax` decimal(12,2) DEFAULT NULL,
  `sales_tax` decimal(12,2) DEFAULT NULL,
  `purchase_extra` decimal(12,2) DEFAULT NULL,
  `sales_extra` decimal(12,2) DEFAULT NULL,
  `reward` decimal(12,2) DEFAULT NULL,
  `penalty` decimal(12,2) DEFAULT NULL,
  `profit` decimal(12,2) DEFAULT NULL,
  `profit_rate` decimal(6,3) DEFAULT NULL,
  `report_date` date NOT NULL,
  `project_id` bigint NOT NULL,
  PRIMARY KEY (`id`),
  KEY `report_profitanalysi_project_id_d02701fe_fk_project_p` (`project_id`),
  CONSTRAINT `report_profitanalysi_project_id_d02701fe_fk_project_p` FOREIGN KEY (`project_id`) REFERENCES `project_project` (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `report_settlementreport`
--

DROP TABLE IF EXISTS `report_settlementreport`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `report_settlementreport` (
  `id` bigint NOT NULL AUTO_INCREMENT,
  `reward_amount` decimal(12,2) DEFAULT NULL,
  `penalty_amount` decimal(12,2) DEFAULT NULL,
  `net_amount` decimal(12,2) DEFAULT NULL,
  `status` varchar(20) NOT NULL,
  `report_date` date NOT NULL,
  `project_id` bigint NOT NULL,
  PRIMARY KEY (`id`),
  KEY `report_settlementrep_project_id_8e081395_fk_project_p` (`project_id`),
  CONSTRAINT `report_settlementrep_project_id_8e081395_fk_project_p` FOREIGN KEY (`project_id`) REFERENCES `project_project` (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `settlement_purchasesettlement`
--

DROP TABLE IF EXISTS `settlement_purchasesettlement`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `settlement_purchasesettlement` (
  `id` bigint NOT NULL AUTO_INCREMENT,
  `settlement_no` varchar(50) NOT NULL,
  `supplier_name` varchar(200) NOT NULL,
  `settlement_amount` decimal(15,2) NOT NULL,
  `tax_amount` decimal(12,2) NOT NULL,
  `surcharge` decimal(12,2) NOT NULL,
  `total_amount` decimal(15,2) NOT NULL,
  `deduction_amount` decimal(12,2) NOT NULL,
  `final_amount` decimal(15,2) NOT NULL,
  `payment_status` varchar(20) NOT NULL,
  `status` varchar(20) NOT NULL,
  `approver` varchar(100) NOT NULL,
  `approved_at` datetime(6) DEFAULT NULL,
  `approval_remark` longtext NOT NULL,
  `remark` longtext NOT NULL,
  `created_at` datetime(6) NOT NULL,
  `updated_at` datetime(6) NOT NULL,
  `contract_id` bigint DEFAULT NULL,
  `project_id` bigint DEFAULT NULL,
  `already_paid_amount` decimal(12,2) DEFAULT NULL,
  `tail_amount` decimal(12,2) DEFAULT NULL,
  `settlement_qty` decimal(10,3) DEFAULT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `settlement_no` (`settlement_no`),
  KEY `settlement_purchases_contract_id_ba14bcc4_fk_contract_` (`contract_id`),
  KEY `settlement_purchases_project_id_8343ab19_fk_project_p` (`project_id`),
  CONSTRAINT `settlement_purchases_contract_id_ba14bcc4_fk_contract_` FOREIGN KEY (`contract_id`) REFERENCES `contract_contract` (`id`),
  CONSTRAINT `settlement_purchases_project_id_8343ab19_fk_project_p` FOREIGN KEY (`project_id`) REFERENCES `project_project` (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `settlement_rewardpunishmentsettlement`
--

DROP TABLE IF EXISTS `settlement_rewardpunishmentsettlement`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `settlement_rewardpunishmentsettlement` (
  `id` bigint NOT NULL AUTO_INCREMENT,
  `settlement_no` varchar(50) NOT NULL,
  `settlement_type` varchar(20) NOT NULL,
  `reason` varchar(500) NOT NULL,
  `amount` decimal(12,2) NOT NULL,
  `counterparty` varchar(200) NOT NULL,
  `status` varchar(20) NOT NULL,
  `confirmed_at` datetime(6) DEFAULT NULL,
  `remark` longtext NOT NULL,
  `created_at` datetime(6) NOT NULL,
  `updated_at` datetime(6) NOT NULL,
  `project_id` bigint DEFAULT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `settlement_no` (`settlement_no`),
  KEY `settlement_rewardpun_project_id_ce091cc1_fk_project_p` (`project_id`),
  CONSTRAINT `settlement_rewardpun_project_id_ce091cc1_fk_project_p` FOREIGN KEY (`project_id`) REFERENCES `project_project` (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `settlement_salessettlement`
--

DROP TABLE IF EXISTS `settlement_salessettlement`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `settlement_salessettlement` (
  `id` bigint NOT NULL AUTO_INCREMENT,
  `settlement_no` varchar(50) NOT NULL,
  `customer_name` varchar(200) NOT NULL,
  `settlement_amount` decimal(15,2) NOT NULL,
  `tax_amount` decimal(12,2) NOT NULL,
  `surcharge` decimal(12,2) NOT NULL,
  `total_amount` decimal(15,2) NOT NULL,
  `deduction_amount` decimal(12,2) NOT NULL,
  `final_amount` decimal(15,2) NOT NULL,
  `payment_status` varchar(20) NOT NULL,
  `status` varchar(20) NOT NULL,
  `approver` varchar(100) NOT NULL,
  `approved_at` datetime(6) DEFAULT NULL,
  `approval_remark` longtext NOT NULL,
  `remark` longtext NOT NULL,
  `created_at` datetime(6) NOT NULL,
  `updated_at` datetime(6) NOT NULL,
  `contract_id` bigint DEFAULT NULL,
  `project_id` bigint DEFAULT NULL,
  `already_paid_amount` decimal(12,2) DEFAULT NULL,
  `tail_amount` decimal(12,2) DEFAULT NULL,
  `settlement_qty` decimal(10,3) DEFAULT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `settlement_no` (`settlement_no`),
  KEY `settlement_salessett_contract_id_c7160ea0_fk_contract_` (`contract_id`),
  KEY `settlement_salessett_project_id_3c62da55_fk_project_p` (`project_id`),
  CONSTRAINT `settlement_salessett_contract_id_c7160ea0_fk_contract_` FOREIGN KEY (`contract_id`) REFERENCES `contract_contract` (`id`),
  CONSTRAINT `settlement_salessett_project_id_3c62da55_fk_project_p` FOREIGN KEY (`project_id`) REFERENCES `project_project` (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `settlement_taxadjustment`
--

DROP TABLE IF EXISTS `settlement_taxadjustment`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `settlement_taxadjustment` (
  `id` bigint NOT NULL AUTO_INCREMENT,
  `adjustment_no` varchar(50) NOT NULL,
  `tax_type` varchar(50) NOT NULL,
  `adjustment_type` varchar(20) NOT NULL,
  `original_tax_rate` decimal(6,4) DEFAULT NULL,
  `new_tax_rate` decimal(6,4) DEFAULT NULL,
  `taxable_amount` decimal(15,2) DEFAULT NULL,
  `tax_difference` decimal(12,2) DEFAULT NULL,
  `reason` longtext NOT NULL,
  `status` varchar(20) NOT NULL,
  `approver` varchar(100) NOT NULL,
  `approved_at` datetime(6) DEFAULT NULL,
  `remark` longtext NOT NULL,
  `created_at` datetime(6) NOT NULL,
  `updated_at` datetime(6) NOT NULL,
  `contract_id` bigint DEFAULT NULL,
  `project_id` bigint DEFAULT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `adjustment_no` (`adjustment_no`),
  KEY `settlement_taxadjust_contract_id_b60aba5b_fk_contract_` (`contract_id`),
  KEY `settlement_taxadjust_project_id_006b933f_fk_project_p` (`project_id`),
  CONSTRAINT `settlement_taxadjust_contract_id_b60aba5b_fk_contract_` FOREIGN KEY (`contract_id`) REFERENCES `contract_contract` (`id`),
  CONSTRAINT `settlement_taxadjust_project_id_006b933f_fk_project_p` FOREIGN KEY (`project_id`) REFERENCES `project_project` (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `system_approvalflow`
--

DROP TABLE IF EXISTS `system_approvalflow`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `system_approvalflow` (
  `id` bigint NOT NULL AUTO_INCREMENT,
  `name` varchar(200) NOT NULL,
  `flow_type` varchar(50) NOT NULL,
  `steps` json NOT NULL,
  `status` varchar(20) NOT NULL,
  `remark` longtext NOT NULL,
  `created_at` datetime(6) NOT NULL,
  `updated_at` datetime(6) NOT NULL,
  PRIMARY KEY (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `system_datadictionary`
--

DROP TABLE IF EXISTS `system_datadictionary`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `system_datadictionary` (
  `id` bigint NOT NULL AUTO_INCREMENT,
  `category` varchar(50) NOT NULL,
  `key` varchar(100) NOT NULL,
  `value` varchar(300) NOT NULL,
  `sort_order` int NOT NULL,
  `is_active` tinyint(1) NOT NULL,
  `remark` varchar(200) NOT NULL,
  `created_at` datetime(6) NOT NULL,
  `updated_at` datetime(6) NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `system_datadictionary_category_key_53a799e8_uniq` (`category`,`key`),
  KEY `system_datadictionary_category_b79fde1e` (`category`),
  KEY `system_datadictionary_key_07e9630b` (`key`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `system_operationlog`
--

DROP TABLE IF EXISTS `system_operationlog`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `system_operationlog` (
  `id` bigint NOT NULL AUTO_INCREMENT,
  `username` varchar(100) NOT NULL,
  `method` varchar(10) NOT NULL,
  `path` varchar(300) NOT NULL,
  `ip_address` char(39) DEFAULT NULL,
  `user_agent` longtext NOT NULL,
  `request_body` longtext NOT NULL,
  `response_status` int DEFAULT NULL,
  `duration_ms` int DEFAULT NULL,
  `error_message` longtext NOT NULL,
  `created_at` datetime(6) NOT NULL,
  `user_id` int DEFAULT NULL,
  PRIMARY KEY (`id`),
  KEY `system_operationlog_user_id_f75c0602_fk_auth_user_id` (`user_id`),
  CONSTRAINT `system_operationlog_user_id_f75c0602_fk_auth_user_id` FOREIGN KEY (`user_id`) REFERENCES `auth_user` (`id`)
) ENGINE=InnoDB AUTO_INCREMENT=25 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `system_role`
--

DROP TABLE IF EXISTS `system_role`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `system_role` (
  `id` bigint NOT NULL AUTO_INCREMENT,
  `name` varchar(100) NOT NULL,
  `code` varchar(50) NOT NULL,
  `permissions` json NOT NULL,
  `description` longtext NOT NULL,
  `is_active` tinyint(1) NOT NULL,
  `created_at` datetime(6) NOT NULL,
  `updated_at` datetime(6) NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `name` (`name`),
  UNIQUE KEY `code` (`code`)
) ENGINE=InnoDB AUTO_INCREMENT=12 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `system_serialnumberrule`
--

DROP TABLE IF EXISTS `system_serialnumberrule`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `system_serialnumberrule` (
  `id` bigint NOT NULL AUTO_INCREMENT,
  `entity` varchar(50) NOT NULL,
  `prefix` varchar(20) NOT NULL,
  `date_format` varchar(20) NOT NULL,
  `sequence_start` int NOT NULL,
  `sequence_width` int NOT NULL,
  `description` varchar(200) NOT NULL,
  `updated_at` datetime(6) NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `entity` (`entity`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `system_systemconfig`
--

DROP TABLE IF EXISTS `system_systemconfig`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `system_systemconfig` (
  `id` bigint NOT NULL AUTO_INCREMENT,
  `key` varchar(100) NOT NULL,
  `value` longtext NOT NULL,
  `group` varchar(50) NOT NULL,
  `label` varchar(200) NOT NULL,
  `description` varchar(300) NOT NULL,
  `is_active` tinyint(1) NOT NULL,
  `created_at` datetime(6) NOT NULL,
  `updated_at` datetime(6) NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `key` (`key`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `system_userprofile`
--

DROP TABLE IF EXISTS `system_userprofile`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `system_userprofile` (
  `id` bigint NOT NULL AUTO_INCREMENT,
  `phone` varchar(20) NOT NULL,
  `department` varchar(100) NOT NULL,
  `employee_no` varchar(50) NOT NULL,
  `is_active` tinyint(1) NOT NULL,
  `created_at` datetime(6) NOT NULL,
  `user_id` int NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `user_id` (`user_id`),
  CONSTRAINT `system_userprofile_user_id_bd3248f7_fk_auth_user_id` FOREIGN KEY (`user_id`) REFERENCES `auth_user` (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `system_userprofile_roles`
--

DROP TABLE IF EXISTS `system_userprofile_roles`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `system_userprofile_roles` (
  `id` bigint NOT NULL AUTO_INCREMENT,
  `userprofile_id` bigint NOT NULL,
  `role_id` bigint NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `system_userprofile_roles_userprofile_id_role_id_459e3bc3_uniq` (`userprofile_id`,`role_id`),
  KEY `system_userprofile_roles_role_id_cc2781b0_fk_system_role_id` (`role_id`),
  CONSTRAINT `system_userprofile_r_userprofile_id_0247f4f3_fk_system_us` FOREIGN KEY (`userprofile_id`) REFERENCES `system_userprofile` (`id`),
  CONSTRAINT `system_userprofile_roles_role_id_cc2781b0_fk_system_role_id` FOREIGN KEY (`role_id`) REFERENCES `system_role` (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `templates_qualitytemplate`
--

DROP TABLE IF EXISTS `templates_qualitytemplate`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `templates_qualitytemplate` (
  `id` bigint NOT NULL AUTO_INCREMENT,
  `name` varchar(200) NOT NULL,
  `inspection_items` longtext NOT NULL,
  `grade_levels` longtext NOT NULL,
  `is_active` tinyint(1) NOT NULL,
  `remark` longtext NOT NULL,
  `created_at` datetime(6) NOT NULL,
  PRIMARY KEY (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `templates_rewardpunishmenttemplate`
--

DROP TABLE IF EXISTS `templates_rewardpunishmenttemplate`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `templates_rewardpunishmenttemplate` (
  `id` bigint NOT NULL AUTO_INCREMENT,
  `name` varchar(200) NOT NULL,
  `rules` longtext NOT NULL,
  `is_active` tinyint(1) NOT NULL,
  `remark` longtext NOT NULL,
  `created_at` datetime(6) NOT NULL,
  PRIMARY KEY (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `templates_settlementtemplate`
--

DROP TABLE IF EXISTS `templates_settlementtemplate`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `templates_settlementtemplate` (
  `id` bigint NOT NULL AUTO_INCREMENT,
  `name` varchar(200) NOT NULL,
  `payment_stages` longtext NOT NULL,
  `settlement_method` varchar(20) NOT NULL,
  `price_unit` varchar(20) NOT NULL,
  `is_active` tinyint(1) NOT NULL,
  `remark` longtext NOT NULL,
  `created_at` datetime(6) NOT NULL,
  PRIMARY KEY (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `templates_taxratetemplate`
--

DROP TABLE IF EXISTS `templates_taxratetemplate`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `templates_taxratetemplate` (
  `id` bigint NOT NULL AUTO_INCREMENT,
  `name` varchar(100) NOT NULL,
  `tax_rate` decimal(5,2) NOT NULL,
  `tax_type` varchar(20) NOT NULL,
  `remark` longtext NOT NULL,
  `is_active` tinyint(1) NOT NULL,
  `created_at` datetime(6) NOT NULL,
  PRIMARY KEY (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `warehouse_intransitinventory`
--

DROP TABLE IF EXISTS `warehouse_intransitinventory`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `warehouse_intransitinventory` (
  `id` bigint NOT NULL AUTO_INCREMENT,
  `product_name` varchar(200) NOT NULL,
  `quantity` decimal(10,3) NOT NULL,
  `vehicle_plate` varchar(20) NOT NULL,
  `origin` varchar(200) NOT NULL,
  `destination` varchar(200) NOT NULL,
  `status` varchar(20) NOT NULL,
  `depart_date` date DEFAULT NULL,
  `eta_date` date DEFAULT NULL,
  `actual_arrival_date` date DEFAULT NULL,
  `remark` longtext NOT NULL,
  `created_at` datetime(6) NOT NULL,
  `updated_at` datetime(6) NOT NULL,
  `project_id` bigint NOT NULL,
  PRIMARY KEY (`id`),
  KEY `warehouse_intransiti_project_id_2e439cdc_fk_project_p` (`project_id`),
  CONSTRAINT `warehouse_intransiti_project_id_2e439cdc_fk_project_p` FOREIGN KEY (`project_id`) REFERENCES `project_project` (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `warehouse_inventoryadjustment`
--

DROP TABLE IF EXISTS `warehouse_inventoryadjustment`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `warehouse_inventoryadjustment` (
  `id` bigint NOT NULL AUTO_INCREMENT,
  `adjustment_no` varchar(50) NOT NULL,
  `product_name` varchar(200) NOT NULL,
  `inventory_type` varchar(20) NOT NULL,
  `adjustment_type` varchar(20) NOT NULL,
  `before_quantity` decimal(10,3) NOT NULL,
  `adjustment_quantity` decimal(10,3) NOT NULL,
  `after_quantity` decimal(10,3) NOT NULL,
  `reason` longtext NOT NULL,
  `operator` varchar(100) NOT NULL,
  `status` varchar(20) NOT NULL,
  `approved_at` datetime(6) DEFAULT NULL,
  `remark` longtext NOT NULL,
  `created_at` datetime(6) NOT NULL,
  `updated_at` datetime(6) NOT NULL,
  `project_id` bigint DEFAULT NULL,
  `approver` varchar(100) NOT NULL,
  `history` json NOT NULL DEFAULT (_utf8mb4'[]'),
  `target_id` bigint unsigned DEFAULT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `adjustment_no` (`adjustment_no`),
  KEY `warehouse_inventorya_project_id_10359298_fk_project_p` (`project_id`),
  CONSTRAINT `warehouse_inventorya_project_id_10359298_fk_project_p` FOREIGN KEY (`project_id`) REFERENCES `project_project` (`id`),
  CONSTRAINT `warehouse_inventoryadjustment_chk_1` CHECK ((`target_id` >= 0))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `warehouse_physicalinventory`
--

DROP TABLE IF EXISTS `warehouse_physicalinventory`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `warehouse_physicalinventory` (
  `id` bigint NOT NULL AUTO_INCREMENT,
  `product_name` varchar(200) NOT NULL,
  `quantity` decimal(10,3) NOT NULL,
  `unit_price` decimal(10,2) DEFAULT NULL,
  `total_amount` decimal(15,2) DEFAULT NULL,
  `status` varchar(20) NOT NULL,
  `storage_date` date DEFAULT NULL,
  `location` varchar(100) NOT NULL,
  `remark` longtext NOT NULL,
  `created_at` datetime(6) NOT NULL,
  `updated_at` datetime(6) NOT NULL,
  `project_id` bigint NOT NULL,
  `warehouse_id` bigint DEFAULT NULL,
  `locked_customer` varchar(200) NOT NULL,
  `locked_for_sale` tinyint(1) NOT NULL,
  `locked_qty` decimal(10,3) DEFAULT NULL,
  PRIMARY KEY (`id`),
  KEY `warehouse_physicalin_project_id_b207dbae_fk_project_p` (`project_id`),
  KEY `warehouse_physicalin_warehouse_id_6022881e_fk_warehouse` (`warehouse_id`),
  CONSTRAINT `warehouse_physicalin_project_id_b207dbae_fk_project_p` FOREIGN KEY (`project_id`) REFERENCES `project_project` (`id`),
  CONSTRAINT `warehouse_physicalin_warehouse_id_6022881e_fk_warehouse` FOREIGN KEY (`warehouse_id`) REFERENCES `warehouse_warehouse` (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `warehouse_product`
--

DROP TABLE IF EXISTS `warehouse_product`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `warehouse_product` (
  `id` bigint NOT NULL AUTO_INCREMENT,
  `name` varchar(200) NOT NULL,
  `spec` varchar(100) NOT NULL,
  `unit` varchar(20) NOT NULL,
  PRIMARY KEY (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `warehouse_qualitypendinginventory`
--

DROP TABLE IF EXISTS `warehouse_qualitypendinginventory`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `warehouse_qualitypendinginventory` (
  `id` bigint NOT NULL AUTO_INCREMENT,
  `product_name` varchar(200) NOT NULL,
  `quantity` decimal(10,3) NOT NULL,
  `sample_no` varchar(50) NOT NULL,
  `status` varchar(20) NOT NULL,
  `submit_date` date DEFAULT NULL,
  `report_date` date DEFAULT NULL,
  `result` varchar(200) NOT NULL,
  `warehouse_name` varchar(200) NOT NULL,
  `remark` longtext NOT NULL,
  `created_at` datetime(6) NOT NULL,
  `updated_at` datetime(6) NOT NULL,
  `project_id` bigint NOT NULL,
  PRIMARY KEY (`id`),
  KEY `warehouse_qualitypen_project_id_d75eaa9e_fk_project_p` (`project_id`),
  CONSTRAINT `warehouse_qualitypen_project_id_d75eaa9e_fk_project_p` FOREIGN KEY (`project_id`) REFERENCES `project_project` (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `warehouse_virtualtophysicaltransfer`
--

DROP TABLE IF EXISTS `warehouse_virtualtophysicaltransfer`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `warehouse_virtualtophysicaltransfer` (
  `id` bigint NOT NULL AUTO_INCREMENT,
  `transfer_no` varchar(50) NOT NULL,
  `transfer_quantity` decimal(10,3) NOT NULL,
  `transfer_date` date DEFAULT NULL,
  `operator` varchar(100) NOT NULL,
  `remark` longtext NOT NULL,
  `created_at` datetime(6) NOT NULL,
  `physical_id` bigint NOT NULL,
  `virtual_id` bigint NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `transfer_no` (`transfer_no`),
  KEY `warehouse_virtualtop_physical_id_36f89dac_fk_warehouse` (`physical_id`),
  KEY `warehouse_virtualtop_virtual_id_2d238518_fk_warehouse` (`virtual_id`),
  CONSTRAINT `warehouse_virtualtop_physical_id_36f89dac_fk_warehouse` FOREIGN KEY (`physical_id`) REFERENCES `warehouse_physicalinventory` (`id`),
  CONSTRAINT `warehouse_virtualtop_virtual_id_2d238518_fk_warehouse` FOREIGN KEY (`virtual_id`) REFERENCES `warehouse_virtualwarehouse` (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `warehouse_virtualwarehouse`
--

DROP TABLE IF EXISTS `warehouse_virtualwarehouse`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `warehouse_virtualwarehouse` (
  `id` bigint NOT NULL AUTO_INCREMENT,
  `product_name` varchar(200) NOT NULL,
  `quantity` decimal(10,3) NOT NULL,
  `unit_price` decimal(10,2) DEFAULT NULL,
  `total_amount` decimal(15,2) DEFAULT NULL,
  `status` varchar(20) NOT NULL,
  `storage_date` date DEFAULT NULL,
  `warehouse_name` varchar(200) NOT NULL,
  `remark` longtext NOT NULL,
  `created_at` datetime(6) NOT NULL,
  `updated_at` datetime(6) NOT NULL,
  `project_id` bigint NOT NULL,
  PRIMARY KEY (`id`),
  KEY `warehouse_virtualwar_project_id_7295900a_fk_project_p` (`project_id`),
  CONSTRAINT `warehouse_virtualwar_project_id_7295900a_fk_project_p` FOREIGN KEY (`project_id`) REFERENCES `project_project` (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `warehouse_warehouse`
--

DROP TABLE IF EXISTS `warehouse_warehouse`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `warehouse_warehouse` (
  `id` bigint NOT NULL AUTO_INCREMENT,
  `name` varchar(200) NOT NULL,
  `location` varchar(300) NOT NULL,
  `contact` varchar(100) NOT NULL,
  `phone` varchar(30) NOT NULL,
  `remark` longtext NOT NULL,
  `is_active` tinyint(1) NOT NULL,
  PRIMARY KEY (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `weighing_weighingrecord`
--

DROP TABLE IF EXISTS `weighing_weighingrecord`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `weighing_weighingrecord` (
  `id` bigint NOT NULL AUTO_INCREMENT,
  `weighing_no` varchar(50) NOT NULL,
  `weighing_type` varchar(20) NOT NULL,
  `weighing_time` datetime(6) DEFAULT NULL,
  `weight` decimal(10,3) DEFAULT NULL,
  `remark` longtext NOT NULL,
  `created_at` datetime(6) NOT NULL,
  `project_id` bigint DEFAULT NULL,
  `vehicle_id` bigint NOT NULL,
  `is_reweigh` tinyint(1) NOT NULL,
  `operator` varchar(100) NOT NULL,
  `original_record_id` bigint DEFAULT NULL,
  `site_id` bigint DEFAULT NULL,
  `trip_id` bigint DEFAULT NULL,
  `abnormal_flag` varchar(1) NOT NULL,
  `slip_file_url` varchar(500) NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `weighing_no` (`weighing_no`),
  KEY `weighing_weighingrec_vehicle_id_f3c65c37_fk_partner_v` (`vehicle_id`),
  KEY `weighing_weighingrec_original_record_id_b7b079bb_fk_weighing_` (`original_record_id`),
  KEY `weighing_weighingrecord_site_id_a47e8ba7_fk_partner_site_id` (`site_id`),
  KEY `weighing_weighingrec_project_id_312ef4c0_fk_project_p` (`project_id`),
  KEY `weighing_weighingrec_trip_id_e0300681_fk_weighing_` (`trip_id`),
  CONSTRAINT `weighing_weighingrec_original_record_id_b7b079bb_fk_weighing_` FOREIGN KEY (`original_record_id`) REFERENCES `weighing_weighingrecord` (`id`),
  CONSTRAINT `weighing_weighingrec_project_id_312ef4c0_fk_project_p` FOREIGN KEY (`project_id`) REFERENCES `project_project` (`id`),
  CONSTRAINT `weighing_weighingrec_trip_id_e0300681_fk_weighing_` FOREIGN KEY (`trip_id`) REFERENCES `weighing_weighingtrip` (`id`),
  CONSTRAINT `weighing_weighingrec_vehicle_id_f3c65c37_fk_partner_v` FOREIGN KEY (`vehicle_id`) REFERENCES `partner_vehicle` (`id`),
  CONSTRAINT `weighing_weighingrecord_site_id_a47e8ba7_fk_partner_site_id` FOREIGN KEY (`site_id`) REFERENCES `partner_site` (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `weighing_weighingtrip`
--

DROP TABLE IF EXISTS `weighing_weighingtrip`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `weighing_weighingtrip` (
  `id` bigint NOT NULL AUTO_INCREMENT,
  `trip_no` varchar(50) NOT NULL,
  `trip_count` int NOT NULL,
  `status` varchar(20) NOT NULL,
  `net_weight` decimal(10,3) DEFAULT NULL,
  `remark` longtext NOT NULL,
  `created_at` datetime(6) NOT NULL,
  `updated_at` datetime(6) NOT NULL,
  `gross_record_id` bigint DEFAULT NULL,
  `gross_site_id` bigint DEFAULT NULL,
  `project_id` bigint NOT NULL,
  `tare_record_id` bigint DEFAULT NULL,
  `tare_site_id` bigint DEFAULT NULL,
  `vehicle_id` bigint NOT NULL,
  `abnormal_flag` varchar(1) NOT NULL,
  `slip_file_url` varchar(500) NOT NULL,
  `diff_threshold` decimal(8,3) NOT NULL,
  `transport_task_id` bigint DEFAULT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `trip_no` (`trip_no`),
  UNIQUE KEY `gross_record_id` (`gross_record_id`),
  UNIQUE KEY `tare_record_id` (`tare_record_id`),
  UNIQUE KEY `transport_task_id` (`transport_task_id`),
  KEY `weighing_weighingtrip_gross_site_id_ce6ed63e_fk_partner_site_id` (`gross_site_id`),
  KEY `weighing_weighingtrip_project_id_b7411d7b_fk_project_project_id` (`project_id`),
  KEY `weighing_weighingtrip_tare_site_id_a0e1f0fb_fk_partner_site_id` (`tare_site_id`),
  KEY `weighing_weighingtrip_vehicle_id_5ee4dd1d_fk_partner_vehicle_id` (`vehicle_id`),
  CONSTRAINT `weighing_weighingtri_gross_record_id_8ddbe883_fk_weighing_` FOREIGN KEY (`gross_record_id`) REFERENCES `weighing_weighingrecord` (`id`),
  CONSTRAINT `weighing_weighingtri_tare_record_id_af2cf953_fk_weighing_` FOREIGN KEY (`tare_record_id`) REFERENCES `weighing_weighingrecord` (`id`),
  CONSTRAINT `weighing_weighingtri_transport_task_id_49acc663_fk_logistics` FOREIGN KEY (`transport_task_id`) REFERENCES `logistics_transporttask` (`id`),
  CONSTRAINT `weighing_weighingtrip_gross_site_id_ce6ed63e_fk_partner_site_id` FOREIGN KEY (`gross_site_id`) REFERENCES `partner_site` (`id`),
  CONSTRAINT `weighing_weighingtrip_project_id_b7411d7b_fk_project_project_id` FOREIGN KEY (`project_id`) REFERENCES `project_project` (`id`),
  CONSTRAINT `weighing_weighingtrip_tare_site_id_a0e1f0fb_fk_partner_site_id` FOREIGN KEY (`tare_site_id`) REFERENCES `partner_site` (`id`),
  CONSTRAINT `weighing_weighingtrip_vehicle_id_5ee4dd1d_fk_partner_vehicle_id` FOREIGN KEY (`vehicle_id`) REFERENCES `partner_vehicle` (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping routines for database 'stone_erp'
--
/*!40103 SET TIME_ZONE=@OLD_TIME_ZONE */;

/*!40101 SET SQL_MODE=@OLD_SQL_MODE */;
/*!40014 SET FOREIGN_KEY_CHECKS=@OLD_FOREIGN_KEY_CHECKS */;
/*!40014 SET UNIQUE_CHECKS=@OLD_UNIQUE_CHECKS */;
/*!40101 SET CHARACTER_SET_CLIENT=@OLD_CHARACTER_SET_CLIENT */;
/*!40101 SET CHARACTER_SET_RESULTS=@OLD_CHARACTER_SET_RESULTS */;
/*!40101 SET COLLATION_CONNECTION=@OLD_COLLATION_CONNECTION */;
/*!40111 SET SQL_NOTES=@OLD_SQL_NOTES */;

-- Dump completed on 2026-07-20  9:58:15
