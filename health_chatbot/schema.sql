CREATE DATABASE IF NOT EXISTS health_chatbot CHARACTER SET utf8mb4;
USE health_chatbot;

CREATE TABLE IF NOT EXISTS diseases (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(100) NOT NULL UNIQUE,
    category VARCHAR(80),
    aliases VARCHAR(255),
    description TEXT,
    prevention TEXT,
    when_to_see_doctor TEXT,
    season VARCHAR(20) DEFAULT 'all',
    source VARCHAR(100)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS symptoms (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(100) NOT NULL UNIQUE
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS disease_symptom_map (
    disease_id INT NOT NULL,
    symptom_id INT NOT NULL,
    PRIMARY KEY (disease_id, symptom_id),
    FOREIGN KEY (disease_id) REFERENCES diseases(id) ON DELETE CASCADE,
    FOREIGN KEY (symptom_id) REFERENCES symptoms(id) ON DELETE CASCADE
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS myths (
    id INT AUTO_INCREMENT PRIMARY KEY,
    myth TEXT NOT NULL,
    fact TEXT NOT NULL,
    source VARCHAR(100)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS chat_logs (
    id INT AUTO_INCREMENT PRIMARY KEY,
    session_id VARCHAR(64),
    user_message TEXT,
    lang VARCHAR(5),
    intent VARCHAR(40),
    disease VARCHAR(100),
    bot_response TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS feedback (
    id INT AUTO_INCREMENT PRIMARY KEY,
    chat_id INT,
    rating TINYINT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB;
