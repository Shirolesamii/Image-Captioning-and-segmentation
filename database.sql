CREATE DATABASE IF NOT EXISTS image_captioning_segmentation;

USE image_captioning_segmentation;

CREATE TABLE IF NOT EXISTS users (
  id INT AUTO_INCREMENT PRIMARY KEY,
  full_name VARCHAR(100) NOT NULL,
  email VARCHAR(150) NOT NULL UNIQUE,
  password_hash VARCHAR(255) NOT NULL,
  role ENUM('user', 'admin') NOT NULL DEFAULT 'user',
  account_status ENUM('active', 'inactive', 'blocked') NOT NULL DEFAULT 'active',
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS user_sessions (
  id INT AUTO_INCREMENT PRIMARY KEY,
  user_id INT NOT NULL,
  session_token VARCHAR(255) NOT NULL UNIQUE,
  login_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  logout_time TIMESTAMP NULL,
  is_active BOOLEAN NOT NULL DEFAULT TRUE,
  ip_address VARCHAR(45),
  user_agent VARCHAR(255),
  CONSTRAINT fk_user_sessions_user
    FOREIGN KEY (user_id) REFERENCES users(id)
    ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS logout_logs (
  id INT AUTO_INCREMENT PRIMARY KEY,
  user_id INT NOT NULL,
  session_id INT,
  logout_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  logout_reason VARCHAR(100) DEFAULT 'user_logout',
  CONSTRAINT fk_logout_logs_user
    FOREIGN KEY (user_id) REFERENCES users(id)
    ON DELETE CASCADE,
  CONSTRAINT fk_logout_logs_session
    FOREIGN KEY (session_id) REFERENCES user_sessions(id)
    ON DELETE SET NULL
);

CREATE TABLE IF NOT EXISTS uploaded_images (
  id INT AUTO_INCREMENT PRIMARY KEY,
  user_id INT,
  original_file_name VARCHAR(255) NOT NULL,
  stored_file_name VARCHAR(255),
  file_path VARCHAR(500),
  file_type VARCHAR(50),
  file_size_bytes BIGINT,
  image_width INT,
  image_height INT,
  source ENUM('upload', 'camera', 'sample') NOT NULL DEFAULT 'upload',
  uploaded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  CONSTRAINT fk_uploaded_images_user
    FOREIGN KEY (user_id) REFERENCES users(id)
    ON DELETE SET NULL
);

CREATE TABLE IF NOT EXISTS image_analyses (
  id INT AUTO_INCREMENT PRIMARY KEY,
  image_id INT NOT NULL,
  user_id INT,
  detection_confidence DECIMAL(4, 2) DEFAULT 0.55,
  analysis_status ENUM('pending', 'completed', 'failed') NOT NULL DEFAULT 'pending',
  error_message TEXT,
  started_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  completed_at TIMESTAMP NULL,
  CONSTRAINT fk_image_analyses_image
    FOREIGN KEY (image_id) REFERENCES uploaded_images(id)
    ON DELETE CASCADE,
  CONSTRAINT fk_image_analyses_user
    FOREIGN KEY (user_id) REFERENCES users(id)
    ON DELETE SET NULL
);

CREATE TABLE IF NOT EXISTS captions (
  id INT AUTO_INCREMENT PRIMARY KEY,
  analysis_id INT NOT NULL,
  caption_text TEXT NOT NULL,
  model_name VARCHAR(150) DEFAULT 'vit-gpt2-or-blip',
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  CONSTRAINT fk_captions_analysis
    FOREIGN KEY (analysis_id) REFERENCES image_analyses(id)
    ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS segmentation_results (
  id INT AUTO_INCREMENT PRIMARY KEY,
  analysis_id INT NOT NULL,
  class_id INT,
  class_name VARCHAR(100),
  mask_file_path VARCHAR(500),
  overlay_file_path VARCHAR(500),
  model_name VARCHAR(150) DEFAULT 'deeplabv3_resnet50',
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  CONSTRAINT fk_segmentation_results_analysis
    FOREIGN KEY (analysis_id) REFERENCES image_analyses(id)
    ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS scene_summaries (
  id INT AUTO_INCREMENT PRIMARY KEY,
  analysis_id INT NOT NULL,
  people_count INT NOT NULL DEFAULT 0,
  glasses_count INT NOT NULL DEFAULT 0,
  bottles_count INT NOT NULL DEFAULT 0,
  estimated_background VARCHAR(255),
  detection_overlay_path VARCHAR(500),
  model_name VARCHAR(150) DEFAULT 'fasterrcnn_resnet50_fpn',
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  CONSTRAINT fk_scene_summaries_analysis
    FOREIGN KEY (analysis_id) REFERENCES image_analyses(id)
    ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS detected_objects (
  id INT AUTO_INCREMENT PRIMARY KEY,
  analysis_id INT NOT NULL,
  object_label VARCHAR(100) NOT NULL,
  confidence_score DECIMAL(5, 4),
  box_x1 DECIMAL(10, 2),
  box_y1 DECIMAL(10, 2),
  box_x2 DECIMAL(10, 2),
  box_y2 DECIMAL(10, 2),
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  CONSTRAINT fk_detected_objects_analysis
    FOREIGN KEY (analysis_id) REFERENCES image_analyses(id)
    ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS analysis_reports (
  id INT AUTO_INCREMENT PRIMARY KEY,
  analysis_id INT NOT NULL,
  report_title VARCHAR(150) DEFAULT 'Image Analysis Report',
  report_text LONGTEXT,
  report_file_path VARCHAR(500),
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  CONSTRAINT fk_analysis_reports_analysis
    FOREIGN KEY (analysis_id) REFERENCES image_analyses(id)
    ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS app_pages (
  id INT AUTO_INCREMENT PRIMARY KEY,
  page_name VARCHAR(100) NOT NULL,
  file_name VARCHAR(150) NOT NULL UNIQUE,
  page_type ENUM('html', 'css', 'js', 'python', 'sql') NOT NULL,
  description TEXT,
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS activity_logs (
  id INT AUTO_INCREMENT PRIMARY KEY,
  user_id INT,
  activity_type VARCHAR(100) NOT NULL,
  activity_message TEXT,
  activity_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  CONSTRAINT fk_activity_logs_user
    FOREIGN KEY (user_id) REFERENCES users(id)
    ON DELETE SET NULL
);

INSERT INTO users (full_name, email, password_hash, role)
VALUES
  ('Admin User', 'admin@example.com', '$2y$10$replace_this_hash_before_using_login', 'admin')
ON DUPLICATE KEY UPDATE email = email;

INSERT INTO app_pages (page_name, file_name, page_type, description)
VALUES
  ('Login Page', 'login.html', 'html', 'User login screen for the system.'),
  ('Signup Page', 'signup.html', 'html', 'New user account registration screen.'),
  ('Forgot Password Page', 'forgot-password.html', 'html', 'Password reset screen for users who cannot sign in.'),
  ('Home Page', 'home.html', 'html', 'Main dashboard page after login.'),
  ('Home Page Script', 'home.js', 'js', 'Image preview and dashboard status behavior for the home page.'),
  ('Logout Page', 'logout.html', 'html', 'Logout confirmation page.'),
  ('Stylesheet', 'style.css', 'css', 'CSS styling for login, home, and logout pages.'),
  ('Streamlit AI App', 'app/streamlit_app.py', 'python', 'Image captioning, segmentation, detection, and report interface.'),
  ('Database Schema', 'database.sql', 'sql', 'Database tables for users, sessions, images, analysis results, and reports.')
ON DUPLICATE KEY UPDATE
  page_name = VALUES(page_name),
  page_type = VALUES(page_type),
  description = VALUES(description);
