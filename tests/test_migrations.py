import pytest

from conftest import migrate
from database import Database
from passwords import check_password

# The tables made by the first version of the app: numbers as IDs, no keys
FIRST_VERSION = """
CREATE TABLE book (book_id varchar(10), book_name varchar(50), author varchar(20), genre varchar(10), price varchar(7), count int);
CREATE TABLE member (cust_id int, cust_name varchar(20), DOB date, gender char(1), contact int);
CREATE TABLE issue_and_return (book_id varchar(10), cust_id int, date_of_issue date, date_of_return date, days_issued int, days_kept int, penalty int default 0);
CREATE TABLE member_details (cust_id int, mail_id varchar(30), password varchar(20), status varchar(10))"""
# The tables made by the version that added Docker
DOCKER_VERSION = """
CREATE TABLE book (book_id VARCHAR(10) PRIMARY KEY, book_name VARCHAR(100) NOT NULL, author VARCHAR(50) NOT NULL, genre VARCHAR(30), price DECIMAL(7,2), count INT CHECK (count >= 0));
CREATE TABLE member (cust_id VARCHAR(10) PRIMARY KEY, cust_name VARCHAR(50) NOT NULL, dob DATE, gender CHAR(1), contact VARCHAR(15));
CREATE TABLE member_details (cust_id VARCHAR(10) PRIMARY KEY, mail_id VARCHAR(50) UNIQUE, password VARCHAR(100), status VARCHAR(15), FOREIGN KEY (cust_id) REFERENCES member(cust_id) ON DELETE CASCADE);
CREATE TABLE issue_and_return (issue_id INT AUTO_INCREMENT PRIMARY KEY, book_id VARCHAR(10), cust_id VARCHAR(10), date_of_issue DATE, date_of_return DATE, days_issued INT, days_kept INT, penalty INT DEFAULT 0, FOREIGN KEY (book_id) REFERENCES book(book_id) ON DELETE CASCADE, FOREIGN KEY (cust_id) REFERENCES member(cust_id) ON DELETE CASCADE)"""
ROWS = """
INSERT INTO book VALUES ('B1', 'A Book', 'Someone', 'Fantasy', '280.00', 4);
INSERT INTO member VALUES (101, 'Old Member', '1990-01-01', 'O', 5550100);
INSERT INTO member_details VALUES (101, 'old@example.com', 'old password', 'active');
INSERT INTO issue_and_return (book_id, cust_id, date_of_issue, days_issued) VALUES ('B1', 101, '2023-01-01', 14)"""


def run(raw, script):
    for statement in script.split(";\n"):
        raw.execute(statement)


def shape(raw):
    raw.execute("SELECT table_name, column_name, column_type, is_nullable, column_key, column_default "
                "FROM information_schema.columns WHERE table_schema = DATABASE() "
                "ORDER BY table_name, column_name")
    columns = raw.fetchall()
    raw.execute("SELECT table_name, constraint_name, referenced_table_name, delete_rule "
                "FROM information_schema.referential_constraints "
                "WHERE constraint_schema = DATABASE() ORDER BY 1, 2")
    links = raw.fetchall()
    raw.execute("SELECT constraint_name, check_clause FROM information_schema.check_constraints "
                "WHERE constraint_schema = DATABASE()")
    return columns, links, raw.fetchall()


def wipe(raw):
    raw.execute("SELECT DATABASE()")
    name = raw.fetchone()[0]
    for statement in ("DROP DATABASE", "CREATE DATABASE", "USE"):
        raw.execute(f"{statement} {name}")


@pytest.mark.parametrize("old_tables", [FIRST_VERSION, DOCKER_VERSION], ids=["first", "docker"])
def test_old_database_keeps_its_data_and_matches_a_new_one(raw, old_tables):
    migrate()
    new = shape(raw)
    wipe(raw)
    run(raw, old_tables)
    run(raw, ROWS)
    migrate()
    assert shape(raw) == new
    raw.execute("SELECT cust_id, cust_name, contact FROM member")
    assert raw.fetchall() == [("101", "Old Member", "5550100")]
    raw.execute("SELECT cust_id, book_id, days_issued FROM issue_and_return")
    assert raw.fetchall() == [("101", "B1", 14)]
    raw.execute("SELECT password FROM member_details")
    assert check_password(raw.fetchone()[0], "old password")
    Database().close()  # adds no sample data to a library that has rows
    raw.execute("SELECT COUNT(*) FROM member")
    assert raw.fetchone()[0] == 1


def test_bad_rows_stop_the_upgrade_before_any_change(raw):
    run(raw, FIRST_VERSION)
    run(raw, ROWS)
    raw.execute("INSERT INTO issue_and_return (book_id, cust_id) VALUES ('B1', 999)")
    before = shape(raw)
    with pytest.raises(RuntimeError, match="Nothing was changed"):
        migrate()
    after = [c for c in shape(raw)[0] if c[0] != "alembic_version"]
    assert after == before[0]
    raw.execute("DELETE FROM issue_and_return WHERE cust_id = 999")
    migrate()


def test_app_says_how_to_upgrade(raw):
    with pytest.raises(RuntimeError, match="alembic upgrade head"):
        Database()


def test_published_sample_passwords_are_removed(raw):
    migrate("0002")
    raw.execute("INSERT INTO member (cust_id, cust_name) VALUES ('324J79', 'Sam'), ('111A11', 'Real')")
    raw.execute("INSERT INTO member_details (cust_id, password) VALUES ('324J79', 'x'), ('111A11', 'y')")
    migrate()
    raw.execute("SELECT cust_id, password FROM member_details ORDER BY cust_id")
    assert raw.fetchall() == [("111A11", "y"), ("324J79", None)]
