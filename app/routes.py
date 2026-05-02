from flask import Blueprint, render_template, redirect, url_for, flash, \
    request, send_from_directory, current_app
from flask_login import login_user, logout_user, login_required, current_user
from werkzeug.utils import secure_filename
import os
import mimetypes
from app import db
from app.models import User, File
from app.forms import RegistrationForm, LoginForm, FileUploadForm

bp = Blueprint('main', __name__)


def allowed_file(filename, app):
    return '.' in filename and \
        filename.rsplit('.', 1)[1].lower() in app.config['ALLOWED_EXTENSIONS']


@bp.route('/')
def index():
    files = File.query.order_by(File.upload_date.desc()).limit(10).all()
    return render_template('index.html', files=files)


@bp.route('/register', methods=['GET', 'POST'])
def register():
    if current_user.is_authenticated:
        return redirect(url_for('main.dashboard'))

    form = RegistrationForm()
    if form.validate_on_submit():
        user = User(username=form.username.data, email=form.email.data)
        user.set_password(form.password.data)
        db.session.add(user)
        db.session.commit()
        flash('Регистрация успешна! Теперь войдите.', 'success')
        return redirect(url_for('main.login'))

    return render_template('register.html', form=form)


@bp.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('main.dashboard'))

    form = LoginForm()
    if form.validate_on_submit():
        user = User.query.filter_by(username=form.username.data).first()
        if user and user.check_password(form.password.data):
            login_user(user, remember=True)
            next_page = request.args.get('next')
            return redirect(next_page) if next_page else redirect(
                url_for('main.dashboard'))
        flash('Неверное имя пользователя или пароль', 'danger')

    return render_template('login.html', form=form)


@bp.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for('main.index'))


@bp.route('/dashboard')
@login_required
def dashboard():
    files = File.query.filter_by(user_id=current_user.id).order_by(
        File.upload_date.desc()).all()
    return render_template('dashboard.html', files=files)


@bp.route('/upload', methods=['GET', 'POST'])
@login_required
def upload_file():
    form = FileUploadForm()
    if form.validate_on_submit():
        file = form.file.data
        if file and allowed_file(file.filename, current_app):
            filename = secure_filename(file.filename)
            unique_filename = f"{current_user.id}_{filename}"
            filepath = os.path.join(current_app.config['UPLOAD_FOLDER'],
                                    unique_filename)

            os.makedirs(current_app.config['UPLOAD_FOLDER'], exist_ok=True)
            file.save(filepath)

            file_size = os.path.getsize(filepath)
            mime_type = mimetypes.guess_type(filename)[
                            0] or 'application/octet-stream'

            new_file = File(
                title=form.title.data,
                filename=unique_filename,
                original_filename=filename,
                description=form.description.data,
                file_size=file_size,
                mime_type=mime_type,
                owner=current_user
            )
            db.session.add(new_file)
            db.session.commit()

            flash('Файл успешно загружен!', 'success')
            return redirect(url_for('main.dashboard'))
        else:
            flash('Недопустимый тип файла', 'danger')

    return render_template('upload.html', form=form)


@bp.route('/file/<int:file_id>')
def file_detail(file_id):
    file = File.query.get_or_404(file_id)
    return render_template('file_detail.html', file=file)


@bp.route('/download/<int:file_id>')
def download_file(file_id):
    file = File.query.get_or_404(file_id)
    file.download_count += 1
    db.session.commit()

    return send_from_directory(
        current_app.config['UPLOAD_FOLDER'],
        file.filename,
        as_attachment=True,
        download_name=file.original_filename
    )


@bp.route('/delete/<int:file_id>', methods=['POST'])
@login_required
def delete_file(file_id):
    file = File.query.get_or_404(file_id)
    if file.user_id != current_user.id:
        flash('У вас нет прав на удаление этого файла', 'danger')
        return redirect(url_for('main.dashboard'))

    filepath = os.path.join(current_app.config['UPLOAD_FOLDER'],
                            file.filename)
    if os.path.exists(filepath):
        os.remove(filepath)

    db.session.delete(file)
    db.session.commit()
    flash('Файл удалён', 'success')
    return redirect(url_for('main.dashboard'))


@bp.route('/search')
def search():
    query = request.args.get('q', '')
    if query:
        files = File.query.filter(
            (File.title.contains(query)) | (File.description.contains(query))
        ).order_by(File.upload_date.desc()).all()
    else:
        files = []
    return render_template('index.html', files=files, search_query=query)