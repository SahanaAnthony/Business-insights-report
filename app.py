# app.py
import os
from pathlib import Path
from flask import Flask, request, render_template, redirect, url_for, flash, send_from_directory
from werkzeug.utils import secure_filename
from analysis import load_sales_csv, top_products, monthly_trends, create_top_products_chart, create_monthly_trend_chart, compute_kpis

BASE_DIR = Path(__file__).parent.resolve()
UPLOAD_FOLDER = BASE_DIR / 'uploads'
CHART_FOLDER = BASE_DIR / 'static' / 'charts'
ALLOWED_EXT = {'csv', 'xls', 'xlsx'}

UPLOAD_FOLDER.mkdir(exist_ok=True)
CHART_FOLDER.mkdir(parents=True, exist_ok=True)

app = Flask(__name__, template_folder=str(BASE_DIR / 'templates'))
app.config['UPLOAD_FOLDER'] = str(UPLOAD_FOLDER)
app.secret_key = os.environ.get('FLASK_SECRET', 'change_this_secret_in_prod')

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXT

@app.route('/', methods=['GET', 'POST'])
def index():
    if request.method == 'POST':
        if 'file' not in request.files:
            flash('No file part in request')
            return redirect(request.url)
        file = request.files['file']
        if not file or file.filename == '':
            flash('No file selected')
            return redirect(request.url)
        if not allowed_file(file.filename):
            flash('Unsupported file type. Use CSV/XLS/XLSX.')
            return redirect(request.url)

        filename = secure_filename(file.filename)
        filepath = UPLOAD_FOLDER / filename
        file.save(filepath)

        try:
            df = load_sales_csv(str(filepath))
        except Exception as e:
            flash(f"Error loading file: {e}")
            return redirect(request.url)

        # analysis
        top = top_products(df, n=10, by='revenue')
        monthly = monthly_trends(df)
        kpis = compute_kpis(df)

        # charts
        top_chart = CHART_FOLDER / f"top_products_{filename}.png"
        monthly_chart = CHART_FOLDER / f"monthly_trend_{filename}.png"
        create_top_products_chart(top, top_chart, by='revenue')
        create_monthly_trend_chart(monthly, monthly_chart)

        # convert to records for template
        top_records = top.to_dict(orient='records')
        monthly_records = monthly.to_dict(orient='records')

        return render_template('index.html',
                               kpis=kpis,
                               top_products=top_records,
                               monthly_trends=monthly_records,
                               top_chart_url=f"/static/charts/{top_chart.name}",
                               monthly_chart_url=f"/static/charts/{monthly_chart.name}",
                               filename=filename)

    return render_template('index.html')

@app.route('/uploads/<path:filename>')
def download_upload(filename):
    return send_from_directory(app.config['UPLOAD_FOLDER'], filename, as_attachment=True)

if __name__ == '__main__':
    app.run(debug=True, port=5000)

