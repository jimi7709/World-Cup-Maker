CREATE TABLE IF NOT EXISTS worldcups (
    id INT AUTO_INCREMENT PRIMARY KEY,
    title VARCHAR(255) NOT NULL,
    description TEXT,
    thumbnail_path VARCHAR(255),
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
) CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS items (
    id INT AUTO_INCREMENT PRIMARY KEY,
    worldcup_id INT NOT NULL,
    name VARCHAR(255) NOT NULL,
    description TEXT,
    image_path VARCHAR(255),
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (worldcup_id) REFERENCES worldcups(id) ON DELETE CASCADE
) CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS game_sessions (
    id VARCHAR(36) PRIMARY KEY, -- UUID
    worldcup_id INT NOT NULL,
    total_rounds INT NOT NULL, -- 4, 8, 16 ...
    current_round_users INT NOT NULL, -- e.g. 16 (for Round of 16), 8, 4, 2
    status ENUM('PLAYING', 'FINISHED') DEFAULT 'PLAYING',
    winner_id INT NULL,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    FOREIGN KEY (worldcup_id) REFERENCES worldcups(id) ON DELETE CASCADE,
    FOREIGN KEY (winner_id) REFERENCES items(id) ON DELETE SET NULL
) CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS match_history (
    id INT AUTO_INCREMENT PRIMARY KEY,
    game_id VARCHAR(36) NOT NULL,
    round_no INT NOT NULL, -- e.g., 16 (Round of 16), 8 (Quarter-finals), 4 (Semi), 2 (Final)
    match_seq INT NOT NULL, -- Ordering within the round
    left_item_id INT NOT NULL,
    right_item_id INT NOT NULL,
    winner_item_id INT NULL, -- NULL until decided
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (game_id) REFERENCES game_sessions(id) ON DELETE CASCADE,
    FOREIGN KEY (left_item_id) REFERENCES items(id) ON DELETE CASCADE,
    FOREIGN KEY (right_item_id) REFERENCES items(id) ON DELETE CASCADE,
    FOREIGN KEY (winner_item_id) REFERENCES items(id) ON DELETE CASCADE
) CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS comments (
    id INT AUTO_INCREMENT PRIMARY KEY,
    game_id VARCHAR(36),
    worldcup_id INT NOT NULL,
    winner_id INT NOT NULL,
    nickname VARCHAR(20) NOT NULL DEFAULT '익명',
    content VARCHAR(200) NOT NULL,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (game_id) REFERENCES game_sessions(id) ON DELETE SET NULL,
    FOREIGN KEY (worldcup_id) REFERENCES worldcups(id) ON DELETE CASCADE,
    FOREIGN KEY (winner_id) REFERENCES items(id) ON DELETE CASCADE
) CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
