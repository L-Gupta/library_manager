-- Only needed without Docker. Creates the database and the account the app uses.
-- Replace change_me with the DB_PASSWORD in your .env, then run:
--   mysql -u root -p < backend/sql/create_database.sql
-- Then create the tables:
--   alembic upgrade head

CREATE DATABASE IF NOT EXISTS library_manager;
CREATE USER IF NOT EXISTS 'library_app'@'localhost' IDENTIFIED BY 'change_me';
GRANT ALL PRIVILEGES ON library_manager.* TO 'library_app'@'localhost';
