from flask import Flask, render_template, request, redirect, session
from models import db, User, Expense
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime
import os

app = Flask(__name__)
app.secret_key = "secret_key"

app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///database.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db.init_app(app)

with app.app_context():
    db.create_all()


# Головна
@app.route('/')
def index():
    if 'user_id' not in session:
        return redirect('/login')
    return redirect('/expenses')


# Реєстрація
@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        login = request.form['login']
        password = generate_password_hash(request.form['password'])

        user = User(login=login, password=password)
        db.session.add(user)
        db.session.commit()

        return redirect('/login')

    return render_template('register.html')


# Логін
@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        login = request.form['login']
        password = request.form['password']

        user = User.query.filter_by(login=login).first()

        if user and check_password_hash(user.password, password):
            session['user_id'] = user.id
            return redirect('/expenses')

    return render_template('login.html')


# Вихід
@app.route('/logout')
def logout():
    session.clear()
    return redirect('/login')


# Витрати
@app.route('/expenses', methods=['GET', 'POST'])
def expenses():
    # Якщо користувач не авторизований
    if 'user_id' not in session:
        return redirect('/login')

    # Отримуємо користувача
    user = User.query.get(session['user_id'])
    if not user:
        session.clear()
        return redirect('/login')

    # Додаємо нову витрату
    if request.method == 'POST':
        amount = float(request.form['amount'])
        category = request.form['category']
        description = request.form['description']

        # Якщо дата порожня, ставимо сьогоднішню
        date_str = request.form.get('date')
        if not date_str:
            date = datetime.today()
        else:
            date = datetime.strptime(date_str, "%Y-%m-%d")

        expense = Expense(
            user_id=user.id,
            amount=amount,
            category=category,
            description=description,
            date=date
        )
        db.session.add(expense)
        db.session.commit()

    # Витрати тільки за поточний місяць
    now = datetime.now()
    start_month = datetime(now.year, now.month, 1)
    expenses = Expense.query.filter(
        Expense.user_id == user.id,
        Expense.date >= start_month
    ).all()

    total = sum(e.amount for e in expenses)
    remaining = user.budget - total

    today = datetime.today().strftime('%Y-%m-%d')

    return render_template(
        'expenses.html',
        expenses=expenses,
        total=total,
        budget=user.budget,
        remaining=remaining,
        today=today
    )



# Видалення
@app.route('/delete/<int:id>')
def delete(id):
    expense = Expense.query.get(id)
    db.session.delete(expense)
    db.session.commit()
    return redirect('/expenses')


# Редагування
@app.route('/edit/<int:id>', methods=['GET', 'POST'])
def edit(id):
    expense = Expense.query.get(id)

    if request.method == 'POST':
        expense.amount = float(request.form['amount'])
        expense.category = request.form['category']
        expense.description = request.form['description']
        expense.date = datetime.strptime(request.form['date'], "%Y-%m-%d")

        db.session.commit()
        return redirect('/expenses')

    return render_template('edit.html', expense=expense)

@app.route('/set_budget', methods=['POST'])
def set_budget():
    if 'user_id' not in session:
        return redirect('/login')

    user = User.query.get(session['user_id'])
    user.budget = float(request.form['budget'])
    db.session.commit()

    return redirect('/expenses')

@app.before_request
def check_session():
    if 'user_id' in session:
        user = User.query.get(session['user_id'])
        if not user:
            session.clear()




if __name__ == "__main__":
    app.run(debug=True)
