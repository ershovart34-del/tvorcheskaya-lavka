import os
from flask import Flask, request, redirect, render_template, session, url_for, send_from_directory, jsonify
from werkzeug.utils import secure_filename
from datetime import datetime, timedelta
from models import db, User, Order, Product
from exporter import OrderExporter

app = Flask(__name__)
app.config['SECRET_KEY'] = 'secret-key-12345'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///tvorcheskaya.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['UPLOAD_FOLDER'] = 'uploads'
app.config['MAX_CONTENT_LENGTH'] = 50 * 1024 * 1024
app.config['ALLOWED_EXTENSIONS'] = {'png', 'jpg', 'jpeg', 'gif', 'pdf', 'doc', 'docx', 'txt'}

os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

db.init_app(app)
order_exporter = OrderExporter(app)

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in app.config['ALLOWED_EXTENSIONS']

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/auth')
def auth():
    user_id = request.args.get('id', '12345')
    first_name = request.args.get('first_name', 'Тестовый')
    username = request.args.get('username', 'test_user')
    
    if user_id == '1':
        first_name = 'Админ'
        username = 'admin'
        role = 'admin'
    else:
        role = 'guest'
    
    user = User.query.filter_by(telegram_id=str(user_id)).first()
    
    if not user:
        user = User(
            telegram_id=str(user_id),
            username=username,
            first_name=first_name,
            role=role
        )
        db.session.add(user)
        db.session.commit()
    
    session['user_id'] = user.id
    session['role'] = user.role
    
    return redirect(url_for('dashboard'))

@app.route('/dashboard')
def dashboard():
    if 'user_id' not in session:
        return redirect(url_for('index'))
    
    user = User.query.get(session['user_id'])
    orders = Order.query.filter_by(customer_id=user.id).all()
    
    return render_template('dashboard.html', user=user, orders=orders)

@app.route('/create_order', methods=['GET', 'POST'])
def create_order():
    if 'user_id' not in session:
        return redirect(url_for('index'))
    
    if request.method == 'POST':
        customer_name = request.form.get('customer_name')
        service_name = request.form.get('service_name')
        description = request.form.get('description')
        
        order = Order(
            customer_name=customer_name,
            service_name=service_name,
            description=description,
            customer_id=session['user_id'],
            status='new'
        )
        
        db.session.add(order)
        db.session.commit()
        
        return redirect(url_for('dashboard'))
    
    return render_template('create_order.html')

@app.route('/order/<int:order_id>')
def view_order(order_id):
    if 'user_id' not in session:
        return redirect(url_for('index'))
    
    order = Order.query.get_or_404(order_id)
    user = User.query.get(session['user_id'])
    
    return render_template('order_detail.html', order=order, user=user)

# ===== НОВЫЕ МАРШРУТЫ ДЛЯ ПРИЁМА ЗАКАЗОВ =====

@app.route('/admin/orders')
def admin_orders():
    """Просмотр всех заказов для админа"""
    if 'user_id' not in session or session.get('role') != 'admin':
        return 'Доступ запрещен', 403
    
    orders = Order.query.order_by(Order.created_at.desc()).all()
    return render_template('admin_orders.html', orders=orders)

@app.route('/admin/order/<int:order_id>/accept')
def accept_order(order_id):
    """Принять заказ (админ)"""
    if 'user_id' not in session or session.get('role') != 'admin':
        return 'Доступ запрещен', 403
    
    order = Order.query.get_or_404(order_id)
    order.status = 'accepted'
    order.executor_id = session['user_id']
    db.session.commit()
    
    return redirect(url_for('admin_orders'))

@app.route('/admin/order/<int:order_id>/reject')
def reject_order(order_id):
    """Отклонить заказ (админ)"""
    if 'user_id' not in session or session.get('role') != 'admin':
        return 'Доступ запрещен', 403
    
    order = Order.query.get_or_404(order_id)
    order.status = 'rejected'
    db.session.commit()
    
    return redirect(url_for('admin_orders'))

@app.route('/order/<int:order_id>/set_price', methods=['POST'])
def set_order_price(order_id):
    """Установить цену заказа"""
    if 'user_id' not in session:
        return redirect(url_for('index'))
    
    order = Order.query.get_or_404(order_id)
    price = request.form.get('price', type=float)
    
    if price:
        order.price = price
        order.status = 'price_set'
        db.session.commit()
    
    return redirect(url_for('view_order', order_id=order_id))

@app.route('/order/<int:order_id>/pay', methods=['POST'])
def pay_order(order_id):
    """Оплатить заказ"""
    if 'user_id' not in session:
        return redirect(url_for('index'))
    
    order = Order.query.get_or_404(order_id)
    
    if 'payment_proof' in request.files:
        file = request.files['payment_proof']
        if file and allowed_file(file.filename):
            filename = secure_filename(f"payment_{order_id}_{file.filename}")
            file.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))
            order.payment_proof = filename
            order.status = 'paid'
            db.session.commit()
    
    return redirect(url_for('view_order', order_id=order_id))

@app.route('/order/<int:order_id>/complete')
def complete_order(order_id):
    """Завершить заказ"""
    if 'user_id' not in session:
        return redirect(url_for('index'))
    
    order = Order.query.get_or_404(order_id)
    order.status = 'completed'
    db.session.commit()
    
    return redirect(url_for('view_order', order_id=order_id))

@app.route('/admin')
def admin_panel():
    if 'user_id' not in session or session.get('role') != 'admin':
        return 'Доступ запрещен', 403
    
    new_orders = Order.query.filter_by(status='new').count()
    total_orders = Order.query.count()
    total_users = User.query.count()
    
    return render_template('admin.html', 
                         new_orders=new_orders,
                         total_orders=total_orders,
                         total_users=total_users)

@app.route('/admin/reports', methods=['GET', 'POST'])
def admin_reports():
    if 'user_id' not in session or session.get('role') != 'admin':
        return 'Доступ запрещен', 403
    
    if request.method == 'POST':
        start_date = request.form.get('start_date')
        end_date = request.form.get('end_date')
        statuses = request.form.getlist('statuses')
        format_type = request.form.get('format')
        
        if start_date:
            start_date = datetime.strptime(start_date, '%Y-%m-%d')
        if end_date:
            end_date = datetime.strptime(end_date + ' 23:59:59', '%Y-%m-%d %H:%M:%S')
        
        orders_data = order_exporter.get_orders_data(start_date, end_date, statuses)
        
        if not orders_data:
            return render_template('admin_reports.html', error='Нет заказов за выбранный период')
        
        archive_path = order_exporter.create_archive(orders_data, format_type)
        
        return send_from_directory(
            app.config['UPLOAD_FOLDER'],
            os.path.basename(archive_path),
            as_attachment=True
        )
    
    return render_template('admin_reports.html')

@app.route('/shop')
def shop():
    products = Product.query.all()
    return render_template('shop.html', products=products)

@app.route('/admin/add_product', methods=['GET', 'POST'])
def add_product():
    if 'user_id' not in session or session.get('role') != 'admin':
        return 'Доступ запрещен', 403
    
    if request.method == 'POST':
        title = request.form.get('title')
        description = request.form.get('description')
        price = float(request.form.get('price'))
        
        product = Product(
            title=title,
            description=description,
            price=price
        )
        
        db.session.add(product)
        db.session.commit()
        
        return redirect(url_for('shop'))
    
    return render_template('add_product.html')

@app.context_processor
def utility_processor():
    return {'now': datetime.now}

if __name__ == '__main__':
    with app.app_context():
        db.create_all()
        admin = User.query.filter_by(role='admin').first()
        if not admin:
            admin = User(
                telegram_id='1',
                username='admin',
                first_name='Админ',
                role='admin'
            )
            db.session.add(admin)
            db.session.commit()
            print("✅ Администратор создан!")
    
    app.run(debug=True)