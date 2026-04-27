DROP DATABASE IF EXISTS milestone3_db;
CREATE DATABASE milestone3_db;
USE milestone3_db;

DROP TABLE IF EXISTS Transactions;
DROP TABLE IF EXISTS Volume_Tiers;
DROP TABLE IF EXISTS Geo_Fee_Rules;
DROP TABLE IF EXISTS Accounts;
DROP TABLE IF EXISTS Owner_Group_Group_Members;
DROP TABLE IF EXISTS Owner_Group_User_Members;
DROP TABLE IF EXISTS Owner_Groups;
DROP TABLE IF EXISTS Countries;
DROP TABLE IF EXISTS Currencies;
DROP TABLE IF EXISTS Admins;
DROP TABLE IF EXISTS Users;

CREATE TABLE Users (
    user_id INT PRIMARY KEY,
    first_name VARCHAR(50) NOT NULL,
    last_name VARCHAR(50) NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    total_transaction_volume_in_base DECIMAL(18, 2) NOT NULL DEFAULT 0.00,
    CHECK (total_transaction_volume_in_base >= 0)
);

CREATE TABLE Admins (
    admin_id INT PRIMARY KEY,
    password_hash VARCHAR(255) NOT NULL
);

CREATE TABLE Currencies (
    currency_code VARCHAR(20) PRIMARY KEY,
    currency_name VARCHAR(100) NOT NULL,
    exchange_rate_to_base DECIMAL(10, 6) NOT NULL,
    currency_type VARCHAR(30) NOT NULL,
    CHECK (currency_type IN ('NORMAL', 'GROUP_SHARE')),
    CHECK (exchange_rate_to_base >= 0)
);

CREATE TABLE Countries (
    country_name VARCHAR(100) PRIMARY KEY,
    country_code VARCHAR(10) NOT NULL UNIQUE,
    outgoing_tax_rate DECIMAL(10, 6) NOT NULL DEFAULT 0.000000,
    incoming_tax_rate DECIMAL(10, 6) NOT NULL DEFAULT 0.000000,
    CHECK (outgoing_tax_rate >= 0),
    CHECK (incoming_tax_rate >= 0)
);

CREATE TABLE Owner_Groups (
    owner_group_id INT PRIMARY KEY,
    group_name VARCHAR(100) NOT NULL UNIQUE,
    stock_currency_code VARCHAR(20) NOT NULL UNIQUE,
    representative_user_id INT NOT NULL,
    total_share BIGINT NOT NULL DEFAULT 0,
    total_transaction_volume_in_base DECIMAL(18, 2) NOT NULL DEFAULT 0.00,
    FOREIGN KEY (stock_currency_code) REFERENCES Currencies(currency_code),
    FOREIGN KEY (representative_user_id) REFERENCES Users(user_id),
    CHECK (total_share >= 0),
    CHECK (total_transaction_volume_in_base >= 0)
);

CREATE TABLE Owner_Group_User_Members (
    owner_group_id INT NOT NULL,
    user_id INT NOT NULL,
    share_count BIGINT NOT NULL DEFAULT 0,
    PRIMARY KEY (owner_group_id, user_id),
    FOREIGN KEY (owner_group_id) REFERENCES Owner_Groups(owner_group_id),
    FOREIGN KEY (user_id) REFERENCES Users(user_id),
    CHECK (share_count >= 0)
);

CREATE TABLE Owner_Group_Group_Members (
    parent_group_id INT NOT NULL,
    member_group_id INT NOT NULL,
    share_count BIGINT NOT NULL DEFAULT 0,
    PRIMARY KEY (parent_group_id, member_group_id),
    FOREIGN KEY (parent_group_id) REFERENCES Owner_Groups(owner_group_id),
    FOREIGN KEY (member_group_id) REFERENCES Owner_Groups(owner_group_id),
    CHECK (parent_group_id <> member_group_id),
    CHECK (share_count >= 0)
);

CREATE TABLE Accounts (
    account_id INT PRIMARY KEY,
    user_id INT NULL,
    owner_group_id INT NULL,
    currency_code VARCHAR(20) NOT NULL,
    country_name VARCHAR(100) NOT NULL,
    balance DECIMAL(18, 2) NOT NULL DEFAULT 0.00,
    FOREIGN KEY (user_id) REFERENCES Users(user_id),
    FOREIGN KEY (owner_group_id) REFERENCES Owner_Groups(owner_group_id),
    FOREIGN KEY (currency_code) REFERENCES Currencies(currency_code),
    FOREIGN KEY (country_name) REFERENCES Countries(country_name),
    CHECK (
        (user_id IS NOT NULL AND owner_group_id IS NULL)
        OR
        (user_id IS NULL AND owner_group_id IS NOT NULL)
    ),
    CHECK (balance >= 0)
);

CREATE TABLE Geo_Fee_Rules (
    sender_country_name VARCHAR(100) NOT NULL,
    receiver_country_name VARCHAR(100) NOT NULL,
    fixed_fee_in_base DECIMAL(18, 2) NOT NULL DEFAULT 0.00,
    PRIMARY KEY (sender_country_name, receiver_country_name),
    FOREIGN KEY (sender_country_name) REFERENCES Countries(country_name),
    FOREIGN KEY (receiver_country_name) REFERENCES Countries(country_name),
    CHECK (fixed_fee_in_base >= 0)
);

CREATE TABLE Volume_Tiers (
    tier_id INT PRIMARY KEY,
    threshold_in_base DECIMAL(18, 2) NOT NULL UNIQUE,
    percentage_fee_rate DECIMAL(10, 6) NOT NULL,
    CHECK (threshold_in_base > 0),
    CHECK (percentage_fee_rate >= 0)
);

CREATE TABLE Transactions (
    tx_id INT PRIMARY KEY,
    tx_type VARCHAR(30) NOT NULL,
    sender_account_id INT NULL,
    receiver_account_id INT NULL,
    sender_country_name VARCHAR(100) NULL,
    receiver_country_name VARCHAR(100) NULL,
    currency_code VARCHAR(20) NOT NULL,
    amount DECIMAL(18, 2) NOT NULL,
    exchange_rate_to_base_at_tx DECIMAL(10, 6) NOT NULL,
    timestamp DATETIME NOT NULL,
    geo_fixed_fee_in_base DECIMAL(18, 2) NOT NULL DEFAULT 0.00,
    volume_fee_rate DECIMAL(10, 6) NOT NULL DEFAULT 0.000000,
    outgoing_tax_rate DECIMAL(10, 6) NOT NULL DEFAULT 0.000000,
    incoming_tax_rate DECIMAL(10, 6) NOT NULL DEFAULT 0.000000,
    total_tax_deduction DECIMAL(18, 2) NOT NULL DEFAULT 0.00,
    total_fee_deduction DECIMAL(18, 2) NOT NULL DEFAULT 0.00,
    FOREIGN KEY (sender_account_id) REFERENCES Accounts(account_id),
    FOREIGN KEY (receiver_account_id) REFERENCES Accounts(account_id),
    FOREIGN KEY (sender_country_name) REFERENCES Countries(country_name),
    FOREIGN KEY (receiver_country_name) REFERENCES Countries(country_name),
    FOREIGN KEY (currency_code) REFERENCES Currencies(currency_code),
    CHECK (amount > 0),
    CHECK (exchange_rate_to_base_at_tx >= 0),
    CHECK (geo_fixed_fee_in_base >= 0),
    CHECK (volume_fee_rate >= 0),
    CHECK (outgoing_tax_rate >= 0),
    CHECK (incoming_tax_rate >= 0),
    CHECK (total_tax_deduction >= 0),
    CHECK (total_fee_deduction >= 0),
    CHECK (tx_type IN ('TRANSFER', 'ISSUANCE', 'BURN'))
);
