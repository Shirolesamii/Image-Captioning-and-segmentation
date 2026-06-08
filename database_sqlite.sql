PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS users (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  full_name TEXT NOT NULL,
  email TEXT NOT NULL UNIQUE,
  password_hash TEXT NOT NULL,
  role TEXT NOT NULL DEFAULT 'user',
  account_status TEXT NOT NULL DEFAULT 'active',
  created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
  updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS user_sessions (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  user_id INTEGER NOT NULL,
  session_token TEXT NOT NULL UNIQUE,
  login_time DATETIME DEFAULT CURRENT_TIMESTAMP,
  logout_time DATETIME,
  is_active INTEGER NOT NULL DEFAULT 1,
  ip_address TEXT,
  user_agent TEXT,
  FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS logout_logs (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  user_id INTEGER NOT NULL,
  session_id INTEGER,
  logout_time DATETIME DEFAULT CURRENT_TIMESTAMP,
  logout_reason TEXT DEFAULT 'user_logout',
  FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
  FOREIGN KEY (session_id) REFERENCES user_sessions(id) ON DELETE SET NULL
);

CREATE TABLE IF NOT EXISTS uploaded_images (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  user_id INTEGER,
  original_file_name TEXT NOT NULL,
  stored_file_name TEXT,
  file_path TEXT,
  file_type TEXT,
  file_size_bytes INTEGER,
  image_width INTEGER,
  image_height INTEGER,
  source TEXT NOT NULL DEFAULT 'upload',
  uploaded_at DATETIME DEFAULT CURRENT_TIMESTAMP,
  FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE SET NULL
);

CREATE TABLE IF NOT EXISTS image_analyses (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  image_id INTEGER NOT NULL,
  user_id INTEGER,
  detection_confidence REAL DEFAULT 0.55,
  analysis_status TEXT NOT NULL DEFAULT 'pending',
  error_message TEXT,
  started_at DATETIME DEFAULT CURRENT_TIMESTAMP,
  completed_at DATETIME,
  FOREIGN KEY (image_id) REFERENCES uploaded_images(id) ON DELETE CASCADE,
  FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE SET NULL
);

CREATE TABLE IF NOT EXISTS captions (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  analysis_id INTEGER NOT NULL,
  caption_text TEXT NOT NULL,
  model_name TEXT DEFAULT 'vit-gpt2-or-blip',
  created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
  FOREIGN KEY (analysis_id) REFERENCES image_analyses(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS segmentation_results (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  analysis_id INTEGER NOT NULL,
  class_id INTEGER,
  class_name TEXT,
  mask_file_path TEXT,
  overlay_file_path TEXT,
  model_name TEXT DEFAULT 'deeplabv3_resnet50',
  created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
  FOREIGN KEY (analysis_id) REFERENCES image_analyses(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS scene_summaries (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  analysis_id INTEGER NOT NULL,
  people_count INTEGER NOT NULL DEFAULT 0,
  glasses_count INTEGER NOT NULL DEFAULT 0,
  bottles_count INTEGER NOT NULL DEFAULT 0,
  estimated_background TEXT,
  detection_overlay_path TEXT,
  model_name TEXT DEFAULT 'fasterrcnn_resnet50_fpn',
  created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
  FOREIGN KEY (analysis_id) REFERENCES image_analyses(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS detected_objects (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  analysis_id INTEGER NOT NULL,
  object_label TEXT NOT NULL,
  confidence_score REAL,
  box_x1 REAL,
  box_y1 REAL,
  box_x2 REAL,
  box_y2 REAL,
  created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
  FOREIGN KEY (analysis_id) REFERENCES image_analyses(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS analysis_reports (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  analysis_id INTEGER NOT NULL,
  report_title TEXT DEFAULT 'Image Analysis Report',
  report_text TEXT,
  report_file_path TEXT,
  created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
  FOREIGN KEY (analysis_id) REFERENCES image_analyses(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS app_pages (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  page_name TEXT NOT NULL,
  file_name TEXT NOT NULL UNIQUE,
  page_type TEXT NOT NULL,
  description TEXT,
  created_at DATETIME DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS activity_logs (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  user_id INTEGER,
  activity_type TEXT NOT NULL,
  activity_message TEXT,
  activity_time DATETIME DEFAULT CURRENT_TIMESTAMP,
  FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE SET NULL
);

INSERT OR IGNORE INTO users (full_name, email, password_hash, role)
VALUES
  ('Admin User', 'admin@example.com', 'replace_this_hash_before_using_login', 'admin');

INSERT OR IGNORE INTO app_pages (page_name, file_name, page_type, description)
VALUES
  ('Login Page', 'login.html', 'html', 'User login screen for the system.'),
  ('Signup Page', 'signup.html', 'html', 'New user account registration screen.'),
  ('Forgot Password Page', 'forgot-password.html', 'html', 'Password reset screen for users who cannot sign in.'),
  ('Home Page', 'home.html', 'html', 'Main dashboard page after login.'),
  ('Home Page Script', 'home.js', 'js', 'Image preview and dashboard status behavior for the home page.'),
  ('Logout Page', 'logout.html', 'html', 'Logout confirmation page.'),
  ('Stylesheet', 'style.css', 'css', 'CSS styling for login, home, and logout pages.'),
  ('Streamlit AI App', 'app/streamlit_app.py', 'python', 'Image captioning, segmentation, detection, and report interface.'),
  ('Database Schema', 'database_sqlite.sql', 'sql', 'SQLite database tables for users, sessions, images, analysis results, and reports.');
