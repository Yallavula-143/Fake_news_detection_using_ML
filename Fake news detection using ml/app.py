from flask import Flask, render_template, request, session, redirect, url_for
import sqlite3
import re

app = Flask(__name__)
app.secret_key = 'fake-news-detection-secret-key'
app.config['STATIC_FOLDER'] = 'static'

class FakeNewsDetector:
    def __init__(self):
        self.setup_database()
    
    def setup_database(self):
        conn = sqlite3.connect('news_detection.db')
        cursor = conn.cursor()
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS news_analyses (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                full_name TEXT NOT NULL,
                email TEXT NOT NULL,
                phone TEXT NOT NULL,
                news_text TEXT NOT NULL,
                prediction TEXT NOT NULL,
                confidence REAL NOT NULL,
                fake_prob REAL NOT NULL,
                real_prob REAL NOT NULL,
                analysis_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        conn.commit()
        conn.close()
    
    def analyze_news(self, text):
        text_lower = text.lower()
        
        # Fake news indicators with weights
        fake_indicators = {
            'alien': 3, 'aliens': 3, 'amazing': 2, 'secret': 2, 'believe': 2,
            'weird trick': 3, 'flat earth': 3, 'conspiracy': 3, 'hidden truth': 3,
            'whistleblower': 2, 'miracle': 3, 'instant': 2, 'overnight': 2,
            'doctors hate': 3, 'big pharma': 3, 'government hiding': 3,
            'unbelievable': 2, 'shocking': 2, 'breaking exclusive': 2,
            'mainstream media': 2, 'they don\'t want you to know': 3
        }
        
        # Real news indicators
        real_indicators = {
            'study': 2, 'research': 2, 'report': 1, 'data': 1, 'official': 2,
            'announced': 1, 'company': 1, 'economic': 1, 'growth': 1,
            'statistics': 2, 'confirmed': 2, 'scientists': 2, 'university': 2,
            'journal': 2, 'analysis': 1, 'according to': 1, 'experts say': 2,
            'research shows': 2, 'peer-reviewed': 3
        }
        
        fake_score = 0
        real_score = 0
        
        # Calculate scores
        for keyword, weight in fake_indicators.items():
            if keyword in text_lower:
                fake_score += weight
        
        for keyword, weight in real_indicators.items():
            if keyword in text_lower:
                real_score += weight
        
        # Calculate probabilities
        total_score = fake_score + real_score
        if total_score == 0:
            fake_prob = 0.5
        else:
            fake_prob = fake_score / total_score
        
        real_prob = 1 - fake_prob
        
        # Determine result
        if fake_prob > 0.7:
            prediction = "FAKE NEWS"
            confidence = fake_prob
        elif fake_prob > 0.6:
            prediction = "LIKELY FAKE"
            confidence = fake_prob
        elif real_prob > 0.7:
            prediction = "REAL NEWS"
            confidence = real_prob
        elif real_prob > 0.6:
            prediction = "LIKELY REAL"
            confidence = real_prob
        else:
            prediction = "UNCERTAIN"
            confidence = max(fake_prob, real_prob)
        
        return {
            'prediction': prediction,
            'confidence': round(confidence, 3),
            'fake_prob': round(fake_prob, 3),
            'real_prob': round(real_prob, 3),
            'fake_score': fake_score,
            'real_score': real_score
        }
    
    def save_analysis(self, user_data, analysis_result):
        conn = sqlite3.connect('news_detection.db')
        cursor = conn.cursor()
        cursor.execute('''
            INSERT INTO news_analyses 
            (full_name, email, phone, news_text, prediction, confidence, fake_prob, real_prob)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            user_data['full_name'],
            user_data['email'],
            user_data['phone'],
            user_data['news_text'],
            analysis_result['prediction'],
            analysis_result['confidence'],
            analysis_result['fake_prob'],
            analysis_result['real_prob']
        ))
        conn.commit()
        conn.close()

detector = FakeNewsDetector()

@app.route('/')
def home():
    return render_template('index.html')

@app.route('/analyze-news', methods=['POST'])
def analyze_news():
    try:
        # Get form data
        full_name = request.form['full_name']
        email = request.form['email']
        phone = request.form['phone']
        news_text = request.form['news_text']
        
        # Validate required fields
        if not all([full_name, email, phone, news_text]):
            return render_template('index.html', 
                                error='All fields are required!')
        
        # Validate email format
        if not re.match(r'^[^@]+@[^@]+\.[^@]+$', email):
            return render_template('index.html', 
                                error='Please enter a valid email address!')
        
        # Validate phone (basic validation)
        if len(phone) < 10:
            return render_template('index.html', 
                                error='Please enter a valid phone number!')
        
        # Analyze news
        analysis_result = detector.analyze_news(news_text)
        
        # Prepare user data
        user_data = {
            'full_name': full_name,
            'email': email,
            'phone': phone,
            'news_text': news_text
        }
        
        # Save to database
        detector.save_analysis(user_data, analysis_result)
        
        # Store in session for results page
        session['analysis_result'] = analysis_result
        session['user_data'] = user_data
        
        return redirect(url_for('results'))
        
    except Exception as e:
        return render_template('index.html', 
                            error=f'Analysis failed: {str(e)}')

@app.route('/results')
def results():
    analysis_result = session.get('analysis_result')
    user_data = session.get('user_data')
    
    if not analysis_result or not user_data:
        return redirect(url_for('home'))
    
    return render_template('results.html', 
                         result=analysis_result, 
                         user_data=user_data)

@app.route('/admin')
def admin():
    conn = sqlite3.connect('news_detection.db')
    cursor = conn.cursor()
    cursor.execute('''
        SELECT * FROM news_analyses 
        ORDER BY analysis_date DESC 
        LIMIT 100
    ''')
    analyses = cursor.fetchall()
    conn.close()
    
    return render_template('admin.html', analyses=analyses)

if __name__ == '__main__':
    from waitress import serve
    print("🚀 Fake News Detection System Starting...")
    print("🌐 Production Server: Waitress")
    print("📡 Website: http://localhost:5000")
    print("👨‍💼 Admin: http://localhost:5000/admin")
    serve(app, host='0.0.0.0', port=5000)
    