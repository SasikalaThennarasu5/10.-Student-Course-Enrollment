from flask import Flask, render_template, redirect, url_for, flash, request, current_app
from flask_login import LoginManager, login_user, login_required, logout_user, current_user
from models import db, User, Course, Enrollment
from forms import LoginForm, RegisterForm, EnrollForm
from config import Config

def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)
    db.init_app(app)

    login_manager = LoginManager(app)
    login_manager.login_view = 'login'

    @login_manager.user_loader
    def load_user(user_id):
        return User.query.get(int(user_id))

    # ✅ make current_app available in all templates
    @app.context_processor
    def inject_globals():
        return dict(current_app=current_app)

    with app.app_context():
        db.create_all()
        if Course.query.count() == 0:
            db.session.add_all([
                Course(title="Python 101", description="Intro to Python"),
                Course(title="Web Dev with Flask", description="Flask basics"),
                Course(title="Databases", description="SQL & ORM")
            ])
            db.session.commit()

    @app.route('/')
    def index():
        if current_user.is_authenticated:
            courses = Course.query.all()
        else:
            courses = []
        return render_template('index.html', courses=courses, app_name='Enrollment', title='Courses')

    @app.route('/login', methods=['GET', 'POST'])
    def login():
        if current_user.is_authenticated:
            return redirect(url_for('index'))
        form = LoginForm()
        if form.validate_on_submit():
            user = User.query.filter_by(email=form.email.data.lower()).first()
            if user and user.check_password(form.password.data):
                login_user(user, remember=form.remember.data)
                flash('Logged in.', 'success')
                return redirect(url_for('index'))
            flash('Invalid credentials.', 'danger')
        return render_template('login.html', form=form, app_name='Enrollment', title='Login')

    @app.route('/register', methods=['GET', 'POST'])
    def register():
        if current_user.is_authenticated:
            return redirect(url_for('index'))
        form = RegisterForm()
        if form.validate_on_submit():
            if User.query.filter_by(email=form.email.data.lower()).first():
                flash('Email already registered.', 'warning')
            else:
                user = User(email=form.email.data.lower())
                user.set_password(form.password.data)
                db.session.add(user)
                db.session.commit()
                flash('Registration successful. Please log in.', 'success')
                return redirect(url_for('login'))
        return render_template('register.html', form=form, app_name='Enrollment', title='Register')

    @app.route('/logout')
    @login_required
    def logout():
        logout_user()
        flash('Logged out.', 'info')
        return redirect(url_for('login'))

    @app.route('/enroll', methods=['GET', 'POST'])
    @login_required
    def enroll():
        form = EnrollForm()
        form.course.choices = [(c.id, c.title) for c in Course.query.all()]
        if form.validate_on_submit():
            e = Enrollment(user_id=current_user.id, course_id=form.course.data)
            db.session.add(e)
            db.session.commit()
            flash('Enrollment successful.', 'success')
            return redirect(url_for('history'))
        return render_template('enroll.html', form=form, app_name='Enrollment', title='Enroll')

    @app.route('/history')
    @login_required
    def history():
        enrollments = Enrollment.query.filter_by(user_id=current_user.id).all()
        return render_template('history.html', enrollments=enrollments, app_name='Enrollment', title='My Enrollments')

    return app


app = create_app()
if __name__ == "__main__":
    app.run(debug=True)
