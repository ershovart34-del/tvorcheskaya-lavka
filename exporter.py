import csv
import os
import zipfile
from datetime import datetime
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment

class OrderExporter:
    def __init__(self, app):
        self.app = app
        self.upload_folder = app.config['UPLOAD_FOLDER']
    
    def get_orders_data(self, start_date, end_date, statuses):
        from models import Order, GuestTask, Dispute
        
        query = Order.query
        
        if start_date:
            query = query.filter(Order.created_at >= start_date)
        if end_date:
            query = query.filter(Order.created_at <= end_date)
        if statuses and statuses != ['all']:
            query = query.filter(Order.status.in_(statuses))
        
        orders = query.all()
        
        data = []
        for order in orders:
            row = {
                'ID заказа': order.id,
                'Дата создания': order.created_at.strftime('%Y-%m-%d %H:%M'),
                'Дата завершения': order.updated_at.strftime('%Y-%m-%d %H:%M') if order.status == 'completed' else '',
                'Заказчик': order.customer_name,
                'Услуга': order.service_name,
                'Описание': order.description[:100] + '...' if len(order.description) > 100 else order.description,
                'Сумма': order.price or 0,
                'Статус': order.status,
                'Исполнитель': order.executor.first_name if order.executor else 'Не назначен',
                'Чек оплаты': order.payment_proof or ''
            }
            data.append(row)
        
        return data
    
    def export_csv(self, orders_data, output_path):
        if not orders_data:
            return None
        
        keys = orders_data[0].keys()
        with open(output_path, 'w', newline='', encoding='utf-8-sig') as f:
            writer = csv.DictWriter(f, fieldnames=keys)
            writer.writeheader()
            writer.writerows(orders_data)
        
        return output_path
    
    def export_excel(self, orders_data, output_path):
        if not orders_data:
            return None
        
        wb = Workbook()
        ws = wb.active
        ws.title = "Заказы"
        
        headers = list(orders_data[0].keys())
        for col, header in enumerate(headers, 1):
            cell = ws.cell(row=1, column=col)
            cell.value = header
            cell.font = Font(bold=True, color="FFFFFF")
            cell.fill = PatternFill(start_color="0088CC", end_color="0088CC", fill_type="solid")
            cell.alignment = Alignment(horizontal="center")
        
        for row, order in enumerate(orders_data, 2):
            for col, key in enumerate(headers, 1):
                cell = ws.cell(row=row, column=col)
                cell.value = order.get(key, "")
        
        wb.save(output_path)
        return output_path
    
    def create_archive(self, orders_data, format_type):
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        archive_name = f"report_{timestamp}.zip"
        archive_path = os.path.join(self.upload_folder, archive_name)
        
        with zipfile.ZipFile(archive_path, 'w', zipfile.ZIP_DEFLATED) as zipf:
            if format_type == 'csv':
                report_path = os.path.join(self.upload_folder, f"report_{timestamp}.csv")
                self.export_csv(orders_data, report_path)
                zipf.write(report_path, 'report.csv')
                os.remove(report_path)
            
            elif format_type == 'excel':
                report_path = os.path.join(self.upload_folder, f"report_{timestamp}.xlsx")
                self.export_excel(orders_data, report_path)
                zipf.write(report_path, 'report.xlsx')
                os.remove(report_path)
        
        return archive_path