import db

def get_all_classes():
    sql = "SELECT title, value FROM classes ORDER BY id"
    result = db.query(sql)

    classes = {}
    for title, value in result:
        classes[title] = []
    for title, value in result:
        classes[title].append(value)

    return classes

def add_review(title, body, user_id, classes):
    sql = "INSERT INTO reviews (title, body, user_id) VALUES (?, ?, ?)"
    db.execute(sql, [title, body, user_id])

    review_id = db.last_insert_id()

    sql = "INSERT INTO review_classes (review_id, title, value) VALUES (?, ?, ?)"
    for title, value in classes:
        db.execute(sql, [review_id, title, value])

def get_reviews():
    sql = "SELECT id, title FROM reviews ORDER BY id DESC"
    return db.query(sql)

def get_classes(review_id):
    sql = "SELECT title, value FROM review_classes WHERE review_id = ?"
    return db.query(sql, [review_id])


def get_review(review_id):
    sql = """
        SELECT r.id,
               r.title,
               r.body,
               r.user_id,
               u.id user_id,
               u.username
        FROM reviews r
        JOIN users u ON u.id = r.user_id
        WHERE r.id = ?
    """
    result = db.query(sql, [review_id])
    return result[0] if result else None

def update_review(review_id, title, body, classes):
    sql = """
        UPDATE reviews
        SET title = ?,
            body = ?
        WHERE id = ?
    """
    db.execute(sql, [title, body, review_id])

    sql = "DELETE FROM review_classes WHERE review_id = ?"
    db.execute(sql, [review_id])

    sql = "INSERT INTO review_classes (review_id, title, value) VALUES (?, ?, ?)"
    for title, value in classes:
        db.execute(sql, [review_id, title, value])

def remove_review(review_id):
    sql = "DELETE FROM review_classes WHERE review_id = ?"
    db.execute(sql, [review_id])

    sql = "DELETE FROM comments WHERE review_id = ?"
    db.execute(sql, [review_id])

    sql = "DELETE FROM reviews WHERE id = ?"
    db.execute(sql, [review_id])
    
def find_reviews(query):
    sql = """
    SELECT id, title
    FROM reviews
    WHERE title LIKE ? OR body LIKE ?
    ORDER BY id DESC
    """
    like = "%" + query + "%"
    return db.query(sql, [like, like])