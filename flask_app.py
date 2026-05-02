from flask import Flask, render_template_string, request, jsonify, redirect, url_for, session
from werkzeug.utils import secure_filename
import os
import uuid
from pathlib import Path
import json
import base64

from full_body_detector import validate_full_body_image
from size_analyzer import analyze_clothing_size
from tryon_generator import generate_virtual_tryon
from config import config

app = Flask(__name__)
app.secret_key = 'ai_virtual_tryon_secret_key_2024'

UPLOAD_FOLDER = Path('uploads')
UPLOAD_FOLDER.mkdir(exist_ok=True)

ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'webp', 'bmp'}

app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024


def allowed_file(filename):
    return '.' in filename and \
           filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS


def save_file(file):
    if file and allowed_file(file.filename):
        filename = secure_filename(file.filename)
        ext = os.path.splitext(filename)[1]
        unique_filename = f"{uuid.uuid4()}{ext}"
        filepath = UPLOAD_FOLDER / unique_filename
        file.save(filepath)
        return str(filepath)
    return None


def get_image_base64(image_path):
    try:
        with open(image_path, 'rb') as f:
            return base64.b64encode(f.read()).decode('utf-8')
    except:
        return None


HTML_TEMPLATE = """
<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>AI 虚拟试穿系统</title>
    <style>
        * { margin: 0; padding: 0; box-sizing: border-box; }
        body {
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            min-height: 100vh;
            padding: 20px;
        }
        .container {
            max-width: 900px;
            margin: 0 auto;
        }
        .header {
            text-align: center;
            color: white;
            margin-bottom: 30px;
        }
        .header h1 {
            font-size: 2.5rem;
            margin-bottom: 10px;
        }
        .header p {
            font-size: 1.1rem;
            opacity: 0.9;
        }
        .steps {
            display: flex;
            justify-content: center;
            gap: 10px;
            margin-bottom: 30px;
        }
        .step-badge {
            padding: 10px 20px;
            border-radius: 25px;
            font-weight: 600;
            background: rgba(255,255,255,0.2);
            color: white;
        }
        .step-badge.active {
            background: white;
            color: #667eea;
        }
        .step-badge.completed {
            background: #10b981;
            color: white;
        }
        .card {
            background: white;
            border-radius: 20px;
            padding: 30px;
            box-shadow: 0 20px 60px rgba(0,0,0,0.3);
        }
        .card h2 {
            color: #374151;
            margin-bottom: 20px;
            font-size: 1.5rem;
        }
        .upload-area {
            border: 3px dashed #d1d5db;
            border-radius: 15px;
            padding: 50px 20px;
            text-align: center;
            cursor: pointer;
            transition: all 0.3s;
            margin-bottom: 20px;
        }
        .upload-area:hover {
            border-color: #667eea;
            background: #f5f3ff;
        }
        .upload-area.dragover {
            border-color: #667eea;
            background: #f0fdf4;
        }
        .upload-icon {
            font-size: 3rem;
            margin-bottom: 10px;
        }
        .upload-text {
            color: #6b7280;
        }
        .file-input {
            display: none;
        }
        .preview {
            margin-bottom: 20px;
            text-align: center;
        }
        .preview img {
            max-width: 100%;
            max-height: 400px;
            border-radius: 10px;
            box-shadow: 0 5px 20px rgba(0,0,0,0.1);
        }
        .form-group {
            margin-bottom: 20px;
        }
        .form-row {
            display: flex;
            gap: 15px;
        }
        .form-row .form-group {
            flex: 1;
        }
        label {
            display: block;
            margin-bottom: 8px;
            font-weight: 600;
            color: #374151;
        }
        input[type="text"], input[type="number"], select, textarea {
            width: 100%;
            padding: 12px 15px;
            border: 2px solid #e5e7eb;
            border-radius: 10px;
            font-size: 1rem;
            transition: border-color 0.3s;
        }
        input:focus, select:focus, textarea:focus {
            outline: none;
            border-color: #667eea;
        }
        textarea {
            resize: vertical;
            min-height: 100px;
        }
        .btn {
            display: inline-block;
            padding: 15px 40px;
            border-radius: 10px;
            font-size: 1.1rem;
            font-weight: 600;
            cursor: pointer;
            transition: all 0.3s;
            border: none;
        }
        .btn-primary {
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
        }
        .btn-primary:hover {
            transform: translateY(-2px);
            box-shadow: 0 10px 30px rgba(102, 126, 234, 0.4);
        }
        .btn-primary:disabled {
            opacity: 0.5;
            cursor: not-allowed;
            transform: none;
        }
        .btn-secondary {
            background: #f3f4f6;
            color: #374151;
        }
        .btn-secondary:hover {
            background: #e5e7eb;
        }
        .result-box {
            background: #f9fafb;
            border-radius: 15px;
            padding: 25px;
            margin-top: 20px;
        }
        .result-box h3 {
            color: #374151;
            margin-bottom: 15px;
            display: flex;
            align-items: center;
            gap: 10px;
        }
        .result-box.success h3 { color: #10b981; }
        .result-box.error h3 { color: #ef4444; }
        .result-content {
            color: #4b5563;
            line-height: 1.8;
            white-space: pre-wrap;
        }
        .loading {
            display: none;
            text-align: center;
            padding: 20px;
        }
        .spinner {
            width: 50px;
            height: 50px;
            border: 5px solid #e5e7eb;
            border-top: 5px solid #667eea;
            border-radius: 50%;
            animation: spin 1s linear infinite;
            margin: 0 auto 15px;
        }
        @keyframes spin {
            0% { transform: rotate(0deg); }
            100% { transform: rotate(360deg); }
        }
        .loading-text {
            color: #6b7280;
            font-weight: 600;
        }
        .nav-buttons {
            display: flex;
            justify-content: space-between;
            margin-top: 30px;
        }
        .hidden { display: none !important; }
        .optional-note {
            font-size: 0.85rem;
            color: #9ca3af;
            margin-top: 5px;
        }
        .alert {
            padding: 15px 20px;
            border-radius: 10px;
            margin-bottom: 20px;
        }
        .alert-info {
            background: #dbeafe;
            color: #1e40af;
        }
        .alert-warning {
            background: #fef3c7;
            color: #92400e;
        }
        .tabs {
            display: flex;
            gap: 5px;
            margin-bottom: 25px;
        }
        .tab {
            padding: 12px 25px;
            background: #f3f4f6;
            border: none;
            border-radius: 10px;
            cursor: pointer;
            font-weight: 600;
            color: #6b7280;
        }
        .tab.active {
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
        }
        .tab-panel {
            display: none;
        }
        .tab-panel.active {
            display: block;
        }
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>👗 AI 虚拟试穿系统</h1>
            <p>智能尺码分析与虚拟试穿体验</p>
        </div>
        
        <div class="steps">
            <div class="step-badge active" id="step1-badge">📸 步骤 1</div>
            <div class="step-badge" id="step2-badge">📏 步骤 2</div>
            <div class="step-badge" id="step3-badge">👕 步骤 3</div>
        </div>
        
        <div class="card">
            <div id="step1" class="tab-panel active">
                <h2>📸 第一步：上传并检测照片</h2>
                
                <div class="alert alert-info">
                    <strong>💡 提示：</strong>请上传一张包含从头到脚完整身体的清晰照片
                </div>
                
                <div class="upload-area" id="uploadArea">
                    <div class="upload-icon">📷</div>
                    <div class="upload-text">点击或拖拽照片到此处上传</div>
                    <div class="optional-note">支持 JPG、PNG、WebP 格式，最大 16MB</div>
                </div>
                <input type="file" class="file-input" id="fileInput" accept="image/*">
                
                <div class="preview hidden" id="previewArea">
                    <img id="previewImage" src="" alt="预览">
                </div>
                
                <h3 style="margin-top: 30px; margin-bottom: 15px;">ℹ️ 补充信息（可选）</h3>
                <p class="optional-note" style="margin-bottom: 20px;">提供这些信息可以帮助 AI 更准确地分析尺码</p>
                
                <div class="form-row">
                    <div class="form-group">
                        <label for="gender">性别</label>
                        <select id="gender">
                            <option value="">不想透露</option>
                            <option value="男">男</option>
                            <option value="女">女</option>
                        </select>
                    </div>
                    <div class="form-group">
                        <label for="age">年龄</label>
                        <input type="number" id="age" placeholder="例如：25">
                    </div>
                </div>
                
                <div class="form-row">
                    <div class="form-group">
                        <label for="height">身高 (cm)</label>
                        <input type="number" id="height" placeholder="例如：175">
                    </div>
                    <div class="form-group">
                        <label for="weight">体重 (kg)</label>
                        <input type="number" id="weight" placeholder="例如：70">
                    </div>
                </div>
                
                <div class="loading" id="step1Loading">
                    <div class="spinner"></div>
                    <div class="loading-text">正在检测照片，请稍候...</div>
                </div>
                
                <div id="step1Result"></div>
                
                <div style="text-align: center; margin-top: 30px;">
                    <button class="btn btn-primary" id="detectBtn" onclick="detectImage()" disabled>
                        🔍 检测全身照
                    </button>
                </div>
            </div>
            
            <div id="step2" class="tab-panel">
                <h2>📏 第二步：AI 尺码分析</h2>
                
                <div class="alert alert-info">
                    <strong>💡 提示：</strong>AI 将分析您的照片，估计身高体重并推荐合适的服装尺码
                </div>
                
                <div class="preview" id="step2Preview">
                    <img id="step2Image" src="" alt="您的照片">
                </div>
                
                <div class="loading" id="step2Loading">
                    <div class="spinner"></div>
                    <div class="loading-text">AI 正在分析您的体型，请稍候...</div>
                </div>
                
                <div id="step2Result"></div>
                
                <div class="nav-buttons">
                    <button class="btn btn-secondary" onclick="goToStep(1)">← 返回</button>
                    <button class="btn btn-primary" id="analyzeBtn" onclick="analyzeSize()">
                        🧠 开始分析尺码
                    </button>
                </div>
            </div>
            
            <div id="step3" class="tab-panel">
                <h2>👕 第三步：虚拟试穿</h2>
                
                <div class="alert alert-info">
                    <strong>💡 提示：</strong>输入衣服描述或粘贴电商链接，AI 将为您生成试穿效果描述
                </div>
                
                <div class="tabs">
                    <button class="tab active" onclick="switchInputTab('text')">文字描述</button>
                    <button class="tab" onclick="switchInputTab('link')">电商链接</button>
                </div>
                
                <div id="textInput" class="tab-panel active">
                    <div class="form-group">
                        <label for="clothingText">衣服描述</label>
                        <textarea id="clothingText" placeholder="例如：一件蓝色休闲衬衫、黑色修身西装、红色连衣裙..."></textarea>
                    </div>
                </div>
                
                <div id="linkInput" class="tab-panel">
                    <div class="form-group">
                        <label for="clothingLink">电商链接</label>
                        <input type="text" id="clothingLink" placeholder="粘贴淘宝、京东、天猫等商品链接">
                        <div class="optional-note">支持自动解析链接中的商品信息</div>
                    </div>
                </div>
                
                <div class="loading" id="step3Loading">
                    <div class="spinner"></div>
                    <div class="loading-text">AI 正在生成虚拟试穿效果，请稍候...</div>
                </div>
                
                <div id="step3Result"></div>
                
                <div class="nav-buttons">
                    <button class="btn btn-secondary" onclick="goToStep(2)">← 返回</button>
                    <button class="btn btn-primary" id="tryonBtn" onclick="generateTryon()">
                        ✨ 生成虚拟试穿效果
                    </button>
                </div>
            </div>
        </div>
        
        <div style="text-align: center; margin-top: 30px; color: white; opacity: 0.8;">
            <p>支持的大模型：通义千问 | 智谱 AI | 文心一言 | 星火大模型</p>
        </div>
    </div>

    <script>
        let uploadedImagePath = null;
        let imageBase64 = null;
        let userInfo = {};
        
        const uploadArea = document.getElementById('uploadArea');
        const fileInput = document.getElementById('fileInput');
        const previewArea = document.getElementById('previewArea');
        const previewImage = document.getElementById('previewImage');
        const detectBtn = document.getElementById('detectBtn');
        
        uploadArea.addEventListener('click', () => fileInput.click());
        
        uploadArea.addEventListener('dragover', (e) => {
            e.preventDefault();
            uploadArea.classList.add('dragover');
        });
        
        uploadArea.addEventListener('dragleave', () => {
            uploadArea.classList.remove('dragover');
        });
        
        uploadArea.addEventListener('drop', (e) => {
            e.preventDefault();
            uploadArea.classList.remove('dragover');
            const files = e.dataTransfer.files;
            if (files.length > 0) {
                handleFile(files[0]);
            }
        });
        
        fileInput.addEventListener('change', (e) => {
            if (e.target.files.length > 0) {
                handleFile(e.target.files[0]);
            }
        });
        
        function handleFile(file) {
            if (!file.type.startsWith('image/')) {
                alert('请选择图片文件');
                return;
            }
            
            const reader = new FileReader();
            reader.onload = (e) => {
                imageBase64 = e.target.result;
                previewImage.src = imageBase64;
                previewArea.classList.remove('hidden');
                uploadArea.classList.add('hidden');
                detectBtn.disabled = false;
            };
            reader.readAsDataURL(file);
        }
        
        function switchInputTab(type) {
            document.querySelectorAll('.tabs .tab').forEach(t => t.classList.remove('active'));
            event.target.classList.add('active');
            
            if (type === 'text') {
                document.getElementById('textInput').classList.add('active');
                document.getElementById('linkInput').classList.remove('active');
            } else {
                document.getElementById('textInput').classList.remove('active');
                document.getElementById('linkInput').classList.add('active');
            }
        }
        
        function showLoading(stepId) {
            document.getElementById(stepId + 'Loading').classList.remove('hidden');
            document.getElementById(stepId + 'Result').innerHTML = '';
        }
        
        function hideLoading(stepId) {
            document.getElementById(stepId + 'Loading').classList.add('hidden');
        }
        
        function showResult(stepId, success, title, content) {
            const resultDiv = document.getElementById(stepId + 'Result');
            const icon = success ? '✅' : '❌';
            const resultClass = success ? 'success' : 'error';
            resultDiv.innerHTML = `
                <div class="result-box ${resultClass}">
                    <h3>${icon} ${title}</h3>
                    <div class="result-content">${content}</div>
                </div>
            `;
            return success;
        }
        
        async function detectImage() {
            if (!imageBase64) {
                alert('请先上传图片');
                return;
            }
            
            showLoading('step1');
            detectBtn.disabled = true;
            
            const formData = new FormData();
            
            const byteString = atob(imageBase64.split(',')[1]);
            const mimeString = imageBase64.split(',')[0].split(':')[1].split(';')[0];
            const ab = new ArrayBuffer(byteString.length);
            const ia = new Uint8Array(ab);
            for (let i = 0; i < byteString.length; i++) {
                ia[i] = byteString.charCodeAt(i);
            }
            const blob = new Blob([ab], {type: mimeString});
            formData.append('image', blob, 'photo.jpg');
            
            userInfo = {
                gender: document.getElementById('gender').value,
                age: document.getElementById('age').value,
                height: document.getElementById('height').value,
                weight: document.getElementById('weight').value
            };
            formData.append('user_info', JSON.stringify(userInfo));
            
            try {
                const response = await fetch('/detect', {
                    method: 'POST',
                    body: formData
                });
                
                const result = await response.json();
                hideLoading('step1');
                
                if (result.success) {
                    uploadedImagePath = result.image_path;
                    showResult('step1', true, '检测通过', result.message);
                    
                    setTimeout(() => goToStep(2), 1500);
                } else {
                    showResult('step1', false, '检测失败', result.message);
                    detectBtn.disabled = false;
                }
                
            } catch (error) {
                hideLoading('step1');
                showResult('step1', false, '网络错误', '请求失败，请稍后重试：' + error.message);
                detectBtn.disabled = false;
            }
        }
        
        async function analyzeSize() {
            if (!uploadedImagePath) {
                alert('请先完成第一步');
                return;
            }
            
            showLoading('step2');
            document.getElementById('analyzeBtn').disabled = true;
            
            try {
                const response = await fetch('/analyze', {
                    method: 'POST',
                    headers: {'Content-Type': 'application/json'},
                    body: JSON.stringify({
                        image_path: uploadedImagePath,
                        user_info: userInfo
                    })
                });
                
                const result = await response.json();
                hideLoading('step2');
                document.getElementById('analyzeBtn').disabled = false;
                
                if (result.success) {
                    showResult('step2', true, '分析完成', result.formatted);
                } else {
                    showResult('step2', false, '分析失败', result.error || '未知错误');
                }
                
            } catch (error) {
                hideLoading('step2');
                document.getElementById('analyzeBtn').disabled = false;
                showResult('step2', false, '网络错误', '请求失败，请稍后重试：' + error.message);
            }
        }
        
        async function generateTryon() {
            if (!uploadedImagePath) {
                alert('请先完成第一步');
                return;
            }
            
            const textTab = document.querySelector('.tabs .tab.active');
            let clothingInput = '';
            
            if (textTab.textContent.includes('文字描述')) {
                clothingInput = document.getElementById('clothingText').value.trim();
            } else {
                clothingInput = document.getElementById('clothingLink').value.trim();
            }
            
            if (!clothingInput) {
                alert('请输入衣服描述或链接');
                return;
            }
            
            showLoading('step3');
            document.getElementById('tryonBtn').disabled = true;
            
            try {
                const response = await fetch('/tryon', {
                    method: 'POST',
                    headers: {'Content-Type': 'application/json'},
                    body: JSON.stringify({
                        image_path: uploadedImagePath,
                        clothing_input: clothingInput
                    })
                });
                
                const result = await response.json();
                hideLoading('step3');
                document.getElementById('tryonBtn').disabled = false;
                
                if (result.success) {
                    showResult('step3', true, '生成完成', result.formatted);
                } else {
                    showResult('step3', false, '生成失败', result.error || '未知错误');
                }
                
            } catch (error) {
                hideLoading('step3');
                document.getElementById('tryonBtn').disabled = false;
                showResult('step3', false, '网络错误', '请求失败，请稍后重试：' + error.message);
            }
        }
        
        function goToStep(stepNum) {
            for (let i = 1; i <= 3; i++) {
                const badge = document.getElementById(`step${i}-badge`);
                const panel = document.getElementById(`step${i}`);
                
                badge.classList.remove('active', 'completed');
                panel.classList.remove('active');
                
                if (i < stepNum) {
                    badge.classList.add('completed');
                }
            }
            
            document.getElementById(`step${stepNum}-badge`).classList.add('active');
            document.getElementById(`step${stepNum}`).classList.add('active');
            
            if (stepNum === 2 && imageBase64) {
                document.getElementById('step2Image').src = imageBase64;
            }
        }
    </script>
</body>
</html>
"""


@app.route('/')
def index():
    return render_template_string(HTML_TEMPLATE)


@app.route('/detect', methods=['POST'])
def detect():
    try:
        if 'image' not in request.files:
            return jsonify({'success': False, 'message': '没有上传图片'})
        
        file = request.files['image']
        if file.filename == '':
            return jsonify({'success': False, 'message': '没有选择文件'})
        
        image_path = save_file(file)
        if not image_path:
            return jsonify({'success': False, 'message': '不支持的文件格式'})
        
        is_full_body, message, details = validate_full_body_image(image_path)
        
        user_info_str = request.form.get('user_info', '{}')
        try:
            user_info = json.loads(user_info_str)
        except:
            user_info = {}
        
        if is_full_body:
            return jsonify({
                'success': True,
                'message': message,
                'image_path': image_path,
                'user_info': user_info
            })
        else:
            return jsonify({
                'success': False,
                'message': message
            })
            
    except Exception as e:
        return jsonify({
            'success': False,
            'message': f'检测过程中出现错误：{str(e)}'
        })


@app.route('/analyze', methods=['POST'])
def analyze():
    try:
        data = request.get_json()
        image_path = data.get('image_path')
        user_info = data.get('user_info', {})
        
        if not image_path or not os.path.exists(image_path):
            return jsonify({
                'success': False,
                'error': '图片路径无效'
            })
        
        result, formatted = analyze_clothing_size(image_path, user_info)
        
        return jsonify({
            'success': result.get('success', False),
            'formatted': formatted,
            'result': result
        })
        
    except Exception as e:
        return jsonify({
            'success': False,
            'error': f'尺码分析失败：{str(e)}'
        })


@app.route('/tryon', methods=['POST'])
def tryon():
    try:
        data = request.get_json()
        image_path = data.get('image_path')
        clothing_input = data.get('clothing_input')
        
        if not image_path or not os.path.exists(image_path):
            return jsonify({
                'success': False,
                'error': '图片路径无效'
            })
        
        if not clothing_input:
            return jsonify({
                'success': False,
                'error': '请输入衣服描述或链接'
            })
        
        result, formatted, clothing_info = generate_virtual_tryon(
            person_image_path=image_path,
            clothing_input=clothing_input,
            size_analysis=None
        )
        
        return jsonify({
            'success': result.get('success', False),
            'formatted': formatted,
            'result': result,
            'clothing_info': clothing_info
        })
        
    except Exception as e:
        return jsonify({
            'success': False,
            'error': f'虚拟试穿失败：{str(e)}'
        })


def main():
    print("=" * 60)
    print("[*] 正在启动 AI 虚拟试穿系统...")
    print("=" * 60)
    print()
    print("[*] 系统配置：")
    print(f"   - 默认模型提供商：{config.DEFAULT_MODEL_PROVIDER}")
    print(f"   - 上传目录：{UPLOAD_FOLDER.absolute()}")
    print()
    print("[*] 正在启动 Web 服务器...")
    print("   请在浏览器中访问：http://localhost:5000")
    print("   按 Ctrl+C 停止服务器")
    print()
    print("=" * 60)
    
    UPLOAD_FOLDER.mkdir(exist_ok=True)
    
    app.run(
        host='0.0.0.0',
        port=5000,
        debug=False,
        threaded=True
    )


if __name__ == '__main__':
    main()
