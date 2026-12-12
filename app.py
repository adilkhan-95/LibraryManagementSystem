
import os
from flask import Flask, render_template, request, redirect, url_for, flash
from flask_sqlalchemy import SQLAlchemy

app = Flask(__name__)

app.config["SECRET_KEY"] = os.environ.get(
    "SECRET_KEY", "library-management-secret"
)

app.config["SQLALCHEMY_DATABASE_URI"] = os.environ.get(
    "DATABASE_URL", "sqlite:///library.db"
)

app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

db = SQLAlchemy(app)


class Book(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(150), nullable=False)
    author = db.Column(db.String(100), nullable=False)
    isbn = db.Column(db.String(30), unique=True, nullable=False)
    category = db.Column(db.String(80), nullable=False)
    quantity = db.Column(db.Integer, nullable=False, default=1)
    issued = db.Column(db.Integer, nullable=False, default=0)

    @property
    def available(self):
        return self.quantity - self.issued


@app.route("/")
def dashboard():
    books = Book.query.all()

    return render_template(
        "dashboard.html",
        total_titles=len(books),
        total_copies=sum(b.quantity for b in books),
        issued_books=sum(b.issued for b in books),
        available_books=sum(b.available for b in books),
        recent_books=Book.query.order_by(Book.id.desc()).limit(5).all()
    )


@app.route("/books")
def books():
    search = request.args.get("search", "").strip()

    query = Book.query

    if search:
        query = query.filter(
            db.or_(
                Book.title.ilike(f"%{search}%"),
                Book.author.ilike(f"%{search}%"),
                Book.isbn.ilike(f"%{search}%"),
                Book.category.ilike(f"%{search}%")
            )
        )

    return render_template(
        "books.html",
        books=query.order_by(Book.id.desc()).all(),
        search=search
    )


@app.route("/books/add", methods=["GET", "POST"])
def add_book():
    if request.method == "POST":
        title = request.form.get("title", "").strip()
        author = request.form.get("author", "").strip()
        isbn = request.form.get("isbn", "").strip()
        category = request.form.get("category", "").strip()

        try:
            quantity = int(request.form.get("quantity", "1"))
        except ValueError:
            flash("Quantity must be a valid number.", "danger")
            return redirect(url_for("add_book"))

        if not all([title, author, isbn, category]) or quantity < 1:
            flash("Enter valid information in all fields.", "danger")
            return redirect(url_for("add_book"))

        if Book.query.filter_by(isbn=isbn).first():
            flash("This ISBN already exists.", "danger")
            return redirect(url_for("add_book"))

        book = Book(
            title=title,
            author=author,
            isbn=isbn,
            category=category,
            quantity=quantity
        )

        db.session.add(book)
        db.session.commit()

        flash("Book added successfully!", "success")
        return redirect(url_for("books"))

    return render_template("book_form.html", book=None)


@app.route("/books/edit/<int:book_id>", methods=["GET", "POST"])
def edit_book(book_id):
    book = db.get_or_404(Book, book_id)

    if request.method == "POST":
        book.title = request.form.get("title", "").strip()
        book.author = request.form.get("author", "").strip()
        book.isbn = request.form.get("isbn", "").strip()
        book.category = request.form.get("category", "").strip()

        try:
            quantity = int(request.form.get("quantity", "1"))
        except ValueError:
            flash("Invalid quantity.", "danger")
            return redirect(url_for("edit_book", book_id=book.id))

        duplicate = Book.query.filter(
            Book.isbn == book.isbn,
            Book.id != book.id
        ).first()

        if not all([book.title, book.author, book.isbn, book.category]):
            flash("All fields are required.", "danger")
        elif quantity < book.issued:
            flash("Quantity cannot be less than issued copies.", "danger")
        elif duplicate:
            flash("This ISBN is already used by another book.", "danger")
        else:
            book.quantity = quantity
            db.session.commit()
            flash("Book updated successfully!", "success")
            return redirect(url_for("books"))

        return redirect(url_for("edit_book", book_id=book.id))

    return render_template("book_form.html", book=book)


@app.route("/books/delete/<int:book_id>", methods=["POST"])
def delete_book(book_id):
    book = db.get_or_404(Book, book_id)

    if book.issued > 0:
        flash("Return all issued copies before deleting.", "danger")
    else:
        db.session.delete(book)
        db.session.commit()
        flash("Book deleted successfully!", "success")

    return redirect(url_for("books"))


@app.route("/books/issue/<int:book_id>", methods=["POST"])
def issue_book(book_id):
    book = db.get_or_404(Book, book_id)

    if book.available > 0:
        book.issued += 1
        db.session.commit()
        flash("Book issued successfully!", "success")
    else:
        flash("No copies available.", "danger")

    return redirect(url_for("books"))


@app.route("/books/return/<int:book_id>", methods=["POST"])
def return_book(book_id):
    book = db.get_or_404(Book, book_id)

    if book.issued > 0:
        book.issued -= 1
        db.session.commit()
        flash("Book returned successfully!", "success")
    else:
        flash("No issued copies to return.", "danger")

    return redirect(url_for("books"))


with app.app_context():
    db.create_all()


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)))
