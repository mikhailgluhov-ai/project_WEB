from flask import Blueprint, jsonify, request
from flask_login import login_required, current_user
from app import db
from app.models import User, File

api_bp = Blueprint('api', __name__)


@api_bp.route('/files', methods=['GET'])
def get_files():
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 10, type=int)
    files = File.query.order_by(File.upload_date.desc()).paginate(page=page,
                                                                  per_page=per_page)

    return jsonify({
        'files': [f.to_dict() for f in files.items],
        'total': files.total,
        'pages': files.pages,
        'current_page': page
    })


@api_bp.route('/files/<int:file_id>', methods=['GET'])
def get_file(file_id):
    file = File.query.get_or_404(file_id)
    return jsonify(file.to_dict())


@api_bp.route('/files', methods=['POST'])
@login_required
def create_file():
    data = request.get_json()
    if not data or 'title' not in data:
        return jsonify({'error': 'Требуется поле title'}), 400

    new_file = File(
        title=data['title'],
        filename=data.get('filename', 'unknown'),
        original_filename=data.get('original_filename', 'unknown'),
        description=data.get('description', ''),
        owner=current_user
    )
    db.session.add(new_file)
    db.session.commit()

    return jsonify(new_file.to_dict()), 201


@api_bp.route('/files/<int:file_id>', methods=['DELETE'])
@login_required
def delete_file_api(file_id):
    file = File.query.get_or_404(file_id)
    if file.user_id != current_user.id:
        return jsonify({'error': 'Нет прав'}), 403

    db.session.delete(file)
    db.session.commit()
    return jsonify({'message': 'Файл удалён'}), 200


@api_bp.route('/users/<int:user_id>', methods=['GET'])
def get_user(user_id):
    user = User.query.get_or_404(user_id)
    return jsonify(user.to_dict())


@api_bp.route('/stats', methods=['GET'])
def get_stats():
    total_files = File.query.count()
    total_users = User.query.count()
    total_downloads = db.session.query(
        db.func.sum(File.download_count)).scalar() or 0

    return jsonify({
        'total_files': total_files,
        'total_users': total_users,
        'total_downloads': total_downloads
    })