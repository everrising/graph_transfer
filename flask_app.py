from flask import Flask, render_template_string, request, jsonify, redirect, url_for, session, send_from_directory
from werkzeug.utils import secure_filename
import os
import uuid
from pathlib import Path
import json
import base64

from full_body_detector import validate_full_body_image
from size_analyzer import analyze_clothing_size
from tryon_generator import generate_virtual_tryon, TryOnGenerator
from clothing_recommender import recommend_clothing
from config import config

app = Flask(__name__)
app.secret_key = 'ai_virtual_tryon_secret_key_2024'

UPLOAD_FOLDER = Path('uploads')
UPLOAD_FOLDER.mkdir(exist_ok=True)

OUTPUT_FOLDER = Path('output')
OUTPUT_FOLDER.mkdir(exist_ok=True)

ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'webp', 'bmp'}

app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024


@app.route('/output/<filename>')
def serve_output(filename):
    return send_from_directory(OUTPUT_FOLDER, filename)


@app.route('/uploads/<filename>')
def serve_upload(filename):
    return send_from_directory(UPLOAD_FOLDER, filename)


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
            max-width: 1000px;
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
            flex-wrap: wrap;
        }
        .step-badge {
            padding: 10px 20px;
            border-radius: 25px;
            font-weight: 600;
            background: rgba(255,255,255,0.2);
            color: white;
            cursor: pointer;
            transition: all 0.3s;
        }
        .step-badge:hover {
            background: rgba(255,255,255,0.3);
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
            flex-wrap: wrap;
        }
        .form-row .form-group {
            flex: 1;
            min-width: 200px;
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
        .btn-small {
            padding: 10px 20px;
            font-size: 0.9rem;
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
            flex-wrap: wrap;
        }
        .tab {
            padding: 12px 25px;
            background: #f3f4f6;
            border: none;
            border-radius: 10px;
            cursor: pointer;
            font-weight: 600;
            color: #6b7280;
            transition: all 0.3s;
        }
        .tab:hover {
            background: #e5e7eb;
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
        .recommendation-grid {
            display: grid;
            grid-template-columns: repeat(auto-fill, minmax(250px, 1fr));
            gap: 20px;
            margin-top: 20px;
        }
        .recommendation-card {
            border: 2px solid #e5e7eb;
            border-radius: 15px;
            overflow: hidden;
            cursor: pointer;
            transition: all 0.3s;
        }
        .recommendation-card:hover {
            border-color: #667eea;
            transform: translateY(-5px);
            box-shadow: 0 10px 30px rgba(102, 126, 234, 0.2);
        }
        .recommendation-card.selected {
            border-color: #10b981;
            box-shadow: 0 0 0 3px rgba(16, 185, 129, 0.2);
        }
        .recommendation-image {
            width: 100%;
            height: 200px;
            object-fit: cover;
            background: #f3f4f6;
        }
        .recommendation-info {
            padding: 15px;
        }
        .recommendation-name {
            font-weight: 600;
            color: #374151;
            margin-bottom: 5px;
        }
        .recommendation-desc {
            font-size: 0.85rem;
            color: #6b7280;
        }
        .checkbox-group {
            display: flex;
            flex-wrap: wrap;
            gap: 10px;
        }
        .checkbox-item {
            display: flex;
            align-items: center;
            gap: 5px;
            padding: 8px 15px;
            background: #f3f4f6;
            border-radius: 20px;
            cursor: pointer;
            transition: all 0.3s;
        }
        .checkbox-item:hover {
            background: #e5e7eb;
        }
        .checkbox-item.selected {
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
        }
        .checkbox-item input {
            display: none;
        }
        .quick-tags {
            display: flex;
            flex-wrap: wrap;
            gap: 10px;
            margin-bottom: 15px;
        }
        .quick-tag {
            padding: 8px 15px;
            background: #f3f4f6;
            border-radius: 20px;
            cursor: pointer;
            font-size: 0.9rem;
            transition: all 0.3s;
            border: none;
        }
        .quick-tag:hover {
            background: #e5e7eb;
        }
        .quick-tag.selected {
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
        }
        .image-preview-container {
            display: flex;
            gap: 20px;
            flex-wrap: wrap;
            justify-content: center;
            margin-top: 20px;
        }
        .image-preview-box {
            text-align: center;
            flex: 1;
            min-width: 200px;
            max-width: 300px;
        }
        .image-preview-box h4 {
            color: #374151;
            margin-bottom: 10px;
        }
        .comparison-arrow {
            display: flex;
            align-items: center;
            justify-content: center;
            font-size: 2rem;
            color: #667eea;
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
            <div class="step-badge active" id="step0-badge" onclick="goToStep(0)">🎁 衣服推荐</div>
            <div class="step-badge" id="step1-badge" onclick="goToStep(1)">📸 步骤 1</div>
            <div class="step-badge" id="step2-badge" onclick="goToStep(2)">📏 步骤 2</div>
            <div class="step-badge" id="step3-badge" onclick="goToStep(3)">👕 步骤 3</div>
        </div>
        
        <div class="card">
            <div id="step0" class="tab-panel">
                <h2>🎁 智能衣服推荐</h2>
                
                <div class="alert alert-info">
                    <strong>💡 提示：</strong>选择您喜欢的风格、颜色和类型，AI 将为您推荐合适的衣服
                </div>
                
                <div class="form-group">
                    <label>快速标签（点击选择）</label>
                    <div class="quick-tags" id="quickTags">
                        <button type="button" class="quick-tag" data-value="日常休闲">日常休闲</button>
                        <button type="button" class="quick-tag" data-value="商务正装">商务正装</button>
                        <button type="button" class="quick-tag" data-value="运动健身">运动健身</button>
                        <button type="button" class="quick-tag" data-value="时尚潮流">时尚潮流</button>
                        <button type="button" class="quick-tag" data-value="优雅淑女">优雅淑女</button>
                        <button type="button" class="quick-tag" data-value="复古风格">复古风格</button>
                        <button type="button" class="quick-tag" data-value="简约百搭">简约百搭</button>
                        <button type="button" class="quick-tag" data-value="街头嘻哈">街头嘻哈</button>
                    </div>
                </div>
                
                <div class="form-row">
                    <div class="form-group">
                        <label for="recommendGender">性别倾向</label>
                        <select id="recommendGender">
                            <option value="">不限</option>
                            <option value="男士">男士</option>
                            <option value="女士">女士</option>
                            <option value="中性">中性风格</option>
                        </select>
                    </div>
                    <div class="form-group">
                        <label for="recommendSeason">适合季节</label>
                        <select id="recommendSeason">
                            <option value="">不限</option>
                            <option value="春季">春季</option>
                            <option value="夏季">夏季</option>
                            <option value="秋季">秋季</option>
                            <option value="冬季">冬季</option>
                        </select>
                    </div>
                </div>
                
                <div class="form-group">
                    <label for="recommendStyle">喜欢的风格（可多选，用逗号分隔）</label>
                    <input type="text" id="recommendStyle" placeholder="例如：休闲、时尚、商务、运动">
                    <div class="optional-note">或者使用上方的快速标签快速选择</div>
                </div>
                
                <div class="form-group">
                    <label for="recommendColor">喜欢的颜色</label>
                    <input type="text" id="recommendColor" placeholder="例如：蓝色、黑色、白色、红色">
                </div>
                
                <div class="form-group">
                    <label for="recommendType">衣服类型</label>
                    <input type="text" id="recommendType" placeholder="例如：衬衫、T恤、连衣裙、外套、裤子">
                </div>
                
                <div class="form-group">
                    <label for="recommendBudget">预算范围</label>
                    <select id="recommendBudget">
                        <option value="">不限</option>
                        <option value="50-200">50-200元（经济型）</option>
                        <option value="200-500">200-500元（中档）</option>
                        <option value="500-1000">500-1000元（中高档）</option>
                        <option value="1000+">1000元以上（高档）</option>
                    </select>
                </div>
                
                <div class="form-group">
                    <label for="recommendDesc">其他描述（可选）</label>
                    <textarea id="recommendDesc" placeholder="例如：适合约会穿着、需要显身材、喜欢宽松版型等"></textarea>
                </div>
                
                <div class="loading" id="step0Loading">
                    <div class="spinner"></div>
                    <div class="loading-text">AI 正在为您推荐衣服，请稍候...</div>
                </div>
                
                <div id="step0Result"></div>
                
                <div id="recommendationsContainer" class="hidden">
                    <h3 style="margin-top: 20px; color: #374151;">✨ 为您推荐</h3>
                    <p class="optional-note">点击选择您喜欢的衣服，将自动填充到试穿步骤</p>
                    <div id="recommendationsGrid" class="recommendation-grid"></div>
                    <div style="text-align: center; margin-top: 20px;">
                        <button type="button" class="btn btn-primary" id="useSelectedBtn" onclick="useSelectedRecommendation()" disabled>
                            🛒 使用选中的衣服进行试穿
                        </button>
                    </div>
                </div>
                
                <div class="nav-buttons">
                    <button class="btn btn-secondary" onclick="goToStep(1)">跳过推荐，直接上传照片 →</button>
                    <button class="btn btn-primary" id="recommendBtn" onclick="getRecommendations()">
                        🔮 获取推荐
                    </button>
                </div>
            </div>
            
            <div id="step1" class="tab-panel">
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
                    <strong>💡 提示：</strong>您可以上传衣服图片、输入文字描述或粘贴电商链接
                </div>
                
                <div class="tabs">
                    <button class="tab active" onclick="switchInputTab('image')">📷 上传衣服图片</button>
                    <button class="tab" onclick="switchInputTab('text')">✍️ 文字描述</button>
                    <button class="tab" onclick="switchInputTab('link')">🔗 电商链接</button>
                </div>
                
                <div id="imageInput" class="tab-panel active">
                    <div class="form-group">
                        <label>上传衣服图片</label>
                        <div class="upload-area" id="clothingUploadArea">
                            <div class="upload-icon">👕</div>
                            <div class="upload-text">点击或拖拽衣服图片到此处上传</div>
                            <div class="optional-note">支持 JPG、PNG、WebP 格式</div>
                        </div>
                        <input type="file" class="file-input" id="clothingFileInput" accept="image/*">
                        
                        <div class="preview hidden" id="clothingPreviewArea">
                            <img id="clothingPreviewImage" src="" alt="衣服预览">
                        </div>
                    </div>
                </div>
                
                <div id="textInput" class="tab-panel">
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
        let clothingImagePath = null;
        let imageBase64 = null;
        let clothingImageBase64 = null;
        let userInfo = {};
        let selectedRecommendation = null;
        let recommendations = [];
        
        const uploadArea = document.getElementById('uploadArea');
        const fileInput = document.getElementById('fileInput');
        const previewArea = document.getElementById('previewArea');
        const previewImage = document.getElementById('previewImage');
        const detectBtn = document.getElementById('detectBtn');
        
        const clothingUploadArea = document.getElementById('clothingUploadArea');
        const clothingFileInput = document.getElementById('clothingFileInput');
        const clothingPreviewArea = document.getElementById('clothingPreviewArea');
        const clothingPreviewImage = document.getElementById('clothingPreviewImage');
        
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
        
        clothingUploadArea.addEventListener('click', () => clothingFileInput.click());
        
        clothingUploadArea.addEventListener('dragover', (e) => {
            e.preventDefault();
            clothingUploadArea.classList.add('dragover');
        });
        
        clothingUploadArea.addEventListener('dragleave', () => {
            clothingUploadArea.classList.remove('dragover');
        });
        
        clothingUploadArea.addEventListener('drop', (e) => {
            e.preventDefault();
            clothingUploadArea.classList.remove('dragover');
            const files = e.dataTransfer.files;
            if (files.length > 0) {
                handleClothingFile(files[0]);
            }
        });
        
        clothingFileInput.addEventListener('change', (e) => {
            if (e.target.files.length > 0) {
                handleClothingFile(e.target.files[0]);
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
        
        function handleClothingFile(file) {
            if (!file.type.startsWith('image/')) {
                alert('请选择图片文件');
                return;
            }
            
            const reader = new FileReader();
            reader.onload = (e) => {
                clothingImageBase64 = e.target.result;
                clothingPreviewImage.src = clothingImageBase64;
                clothingPreviewArea.classList.remove('hidden');
                clothingUploadArea.classList.add('hidden');
            };
            reader.readAsDataURL(file);
        }
        
        document.querySelectorAll('.quick-tag').forEach(tag => {
            tag.addEventListener('click', function() {
                this.classList.toggle('selected');
                updateStyleInput();
            });
        });
        
        function updateStyleInput() {
            const selectedTags = Array.from(document.querySelectorAll('.quick-tag.selected'))
                .map(tag => tag.dataset.value);
            document.getElementById('recommendStyle').value = selectedTags.join('、');
        }
        
        function switchInputTab(type) {
            document.querySelectorAll('.tabs .tab').forEach(t => t.classList.remove('active'));
            event.target.classList.add('active');
            
            document.querySelectorAll('#imageInput, #textInput, #linkInput').forEach(p => p.classList.remove('active'));
            document.getElementById(type + 'Input').classList.add('active');
        }
        
        function showLoading(stepId) {
            document.getElementById(stepId + 'Loading').classList.remove('hidden');
            const resultDiv = document.getElementById(stepId + 'Result');
            if (resultDiv) resultDiv.innerHTML = '';
        }
        
        function hideLoading(stepId) {
            document.getElementById(stepId + 'Loading').classList.add('hidden');
        }
        
        function showResult(stepId, success, title, content, imageUrl = null, originalImageUrl = null) {
            const resultDiv = document.getElementById(stepId + 'Result');
            if (!resultDiv) return;
            const icon = success ? '✅' : '❌';
            const resultClass = success ? 'success' : 'error';
            
            let imageHtml = '';
            if (imageUrl) {
                imageHtml = `
                    <div style="margin-top: 20px; padding-top: 20px; border-top: 2px solid #e5e7eb;">
                        <h4 style="color: #374151; margin-bottom: 15px;">🖼️ 试穿效果对比</h4>
                        <div class="image-preview-container">
                            <div class="image-preview-box">
                                <h4>原始照片</h4>
                                <img src="${originalImageUrl || imageBase64}" alt="原始照片" style="max-width: 100%; border-radius: 10px; box-shadow: 0 5px 20px rgba(0,0,0,0.1);">
                            </div>
                            <div class="comparison-arrow">➡️</div>
                            <div class="image-preview-box">
                                <h4>试穿效果</h4>
                                <img src="${imageUrl}" alt="试穿效果" style="max-width: 100%; border-radius: 10px; box-shadow: 0 5px 20px rgba(0,0,0,0.1);">
                            </div>
                        </div>
                    </div>
                `;
            }
            
            resultDiv.innerHTML = `
                <div class="result-box ${resultClass}">
                    <h3>${icon} ${title}</h3>
                    <div class="result-content">${content}</div>
                    ${imageHtml}
                </div>
            `;
            return success;
        }
        
        async function getRecommendations() {
            const preferences = {
                gender: document.getElementById('recommendGender').value,
                season: document.getElementById('recommendSeason').value,
                style: document.getElementById('recommendStyle').value,
                color: document.getElementById('recommendColor').value,
                clothing_type: document.getElementById('recommendType').value,
                budget: document.getElementById('recommendBudget').value,
                description: document.getElementById('recommendDesc').value
            };
            
            const hasPreference = Object.values(preferences).some(v => v && v.trim());
            if (!hasPreference) {
                alert('请至少选择一个偏好条件');
                return;
            }
            
            showLoading('step0');
            document.getElementById('recommendBtn').disabled = true;
            document.getElementById('recommendationsContainer').classList.add('hidden');
            
            try {
                const response = await fetch('/recommend', {
                    method: 'POST',
                    headers: {'Content-Type': 'application/json'},
                    body: JSON.stringify(preferences)
                });
                
                const result = await response.json();
                hideLoading('step0');
                document.getElementById('recommendBtn').disabled = false;
                
                if (result.success) {
                    showResult('step0', true, '推荐完成', `为您找到 ${result.recommendations.length} 件合适的衣服`);
                    displayRecommendations(result.recommendations);
                } else {
                    showResult('step0', false, '推荐失败', result.error || '未知错误');
                }
                
            } catch (error) {
                hideLoading('step0');
                document.getElementById('recommendBtn').disabled = false;
                showResult('step0', false, '网络错误', '请求失败，请稍后重试：' + error.message);
            }
        }
        
        function displayRecommendations(items) {
            recommendations = items;
            selectedRecommendation = null;
            
            const grid = document.getElementById('recommendationsGrid');
            grid.innerHTML = '';
            
            items.forEach((item, index) => {
                const card = document.createElement('div');
                card.className = 'recommendation-card';
                card.dataset.index = index;
                card.onclick = () => selectRecommendation(index);
                
                let imageHtml = '';
                if (item.image_url) {
                    imageHtml = `<img src="${item.image_url}" alt="${item.name}" class="recommendation-image" onerror="this.style.display='none'">`;
                } else {
                    imageHtml = `<div class="recommendation-image" style="display:flex;align-items:center;justify-content:center;color:#9ca3af;font-size:3rem;">👕</div>`;
                }
                
                card.innerHTML = `
                    ${imageHtml}
                    <div class="recommendation-info">
                        <div class="recommendation-name">${item.name || '未命名'}</div>
                        <div class="recommendation-desc">${item.description || item.style || ''}</div>
                        ${item.price ? `<div style="color:#ef4444;font-weight:600;margin-top:5px;">${item.price}</div>` : ''}
                    </div>
                `;
                
                grid.appendChild(card);
            });
            
            document.getElementById('recommendationsContainer').classList.remove('hidden');
            document.getElementById('useSelectedBtn').disabled = true;
        }
        
        function selectRecommendation(index) {
            document.querySelectorAll('.recommendation-card').forEach(card => {
                card.classList.remove('selected');
            });
            
            const card = document.querySelector(`.recommendation-card[data-index="${index}"]`);
            if (card) {
                card.classList.add('selected');
            }
            
            selectedRecommendation = recommendations[index];
            document.getElementById('useSelectedBtn').disabled = false;
        }
        
        function useSelectedRecommendation() {
            if (!selectedRecommendation) {
                alert('请先选择一件衣服');
                return;
            }
            
            let clothingInput = '';
            if (selectedRecommendation.name) {
                clothingInput += selectedRecommendation.name;
            }
            if (selectedRecommendation.style) {
                clothingInput += `，${selectedRecommendation.style}`;
            }
            if (selectedRecommendation.color) {
                clothingInput += `，${selectedRecommendation.color}`;
            }
            if (selectedRecommendation.description) {
                clothingInput += `，${selectedRecommendation.description}`;
            }
            
            document.getElementById('clothingText').value = clothingInput;
            
            switchInputTab('text');
            document.querySelector('.tabs .tab:nth-child(2)').classList.add('active');
            document.querySelector('.tabs .tab:nth-child(1)').classList.remove('active');
            document.querySelector('.tabs .tab:nth-child(3)').classList.remove('active');
            
            goToStep(1);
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
            
            const activeTab = document.querySelector('.tabs .tab.active');
            let clothingInput = '';
            let inputType = '';
            
            if (activeTab.textContent.includes('上传衣服图片')) {
                if (!clothingImageBase64) {
                    alert('请先上传衣服图片');
                    return;
                }
                inputType = 'image';
            } else if (activeTab.textContent.includes('文字描述')) {
                clothingInput = document.getElementById('clothingText').value.trim();
                inputType = 'text';
                if (!clothingInput) {
                    alert('请输入衣服描述');
                    return;
                }
            } else {
                clothingInput = document.getElementById('clothingLink').value.trim();
                inputType = 'link';
                if (!clothingInput) {
                    alert('请输入电商链接');
                    return;
                }
            }
            
            showLoading('step3');
            document.getElementById('tryonBtn').disabled = true;
            
            try {
                let response;
                
                if (inputType === 'image') {
                    const formData = new FormData();
                    formData.append('person_image_path', uploadedImagePath);
                    
                    const byteString = atob(clothingImageBase64.split(',')[1]);
                    const mimeString = clothingImageBase64.split(',')[0].split(':')[1].split(';')[0];
                    const ab = new ArrayBuffer(byteString.length);
                    const ia = new Uint8Array(ab);
                    for (let i = 0; i < byteString.length; i++) {
                        ia[i] = byteString.charCodeAt(i);
                    }
                    const blob = new Blob([ab], {type: mimeString});
                    formData.append('clothing_image', blob, 'clothing.jpg');
                    
                    response = await fetch('/tryon-with-image', {
                        method: 'POST',
                        body: formData
                    });
                } else {
                    response = await fetch('/tryon', {
                        method: 'POST',
                        headers: {'Content-Type': 'application/json'},
                        body: JSON.stringify({
                            image_path: uploadedImagePath,
                            clothing_input: clothingInput,
                            input_type: inputType
                        })
                    });
                }
                
                const result = await response.json();
                hideLoading('step3');
                document.getElementById('tryonBtn').disabled = false;
                
                if (result.success) {
                    let imageUrl = null;
                    if (result.generated_image_base64) {
                        imageUrl = 'data:image/png;base64,' + result.generated_image_base64;
                    } else if (result.generated_image_url) {
                        imageUrl = result.generated_image_url;
                    }
                    
                    showResult('step3', true, '生成完成', result.formatted, imageUrl);
                    
                    if (imageUrl) {
                        console.log('生成的图片 URL:', imageUrl);
                    }
                    
                    if (result.image_generation_message && !imageUrl) {
                        console.log('图像生成信息:', result.image_generation_message);
                    }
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
            for (let i = 0; i <= 3; i++) {
                const badge = document.getElementById(`step${i}-badge`);
                const panel = document.getElementById(`step${i}`);
                
                if (badge) badge.classList.remove('active', 'completed');
                if (panel) panel.classList.remove('active');
                
                if (i < stepNum) {
                    if (badge) badge.classList.add('completed');
                }
            }
            
            const badge = document.getElementById(`step${stepNum}-badge`);
            const panel = document.getElementById(`step${stepNum}`);
            if (badge) badge.classList.add('active');
            if (panel) panel.classList.add('active');
            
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
        
        generated_image_path = result.get('generated_image_path', '')
        generated_image_base64 = ''
        generated_image_url = ''
        
        if generated_image_path and os.path.exists(generated_image_path):
            generated_image_base64 = get_image_base64(generated_image_path)
            filename = os.path.basename(generated_image_path)
            generated_image_url = f'/output/{filename}'
        
        return jsonify({
            'success': result.get('success', False),
            'formatted': formatted,
            'result': result,
            'clothing_info': clothing_info,
            'generated_image_path': generated_image_path,
            'generated_image_url': generated_image_url,
            'generated_image_base64': generated_image_base64,
            'image_generation_message': result.get('image_generation_message', '')
        })
        
    except Exception as e:
        return jsonify({
            'success': False,
            'error': f'虚拟试穿失败：{str(e)}'
        })


@app.route('/tryon-with-image', methods=['POST'])
def tryon_with_image():
    try:
        if 'person_image_path' not in request.form:
            return jsonify({
                'success': False,
                'error': '缺少人物图片路径'
            })
        
        if 'clothing_image' not in request.files:
            return jsonify({
                'success': False,
                'error': '请上传衣服图片'
            })
        
        person_image_path = request.form.get('person_image_path')
        clothing_image_file = request.files['clothing_image']
        
        if not person_image_path or not os.path.exists(person_image_path):
            return jsonify({
                'success': False,
                'error': '人物图片路径无效'
            })
        
        clothing_image_path = save_file(clothing_image_file)
        if not clothing_image_path:
            return jsonify({
                'success': False,
                'error': '不支持的衣服图片格式'
            })
        
        from tryon_generator import TryOnGenerator
        generator = TryOnGenerator()
        
        clothing_info = generator.analyze_clothing_image(clothing_image_path)
        
        clothing_desc = clothing_info.get('clothing_description', '上传的衣服图片')
        if not clothing_desc or clothing_desc == '上传的衣服图片':
            clothing_desc = '用户上传的衣服'
        
        result = generator.generate_tryon_effect_with_clothing_image(
            person_image_path=person_image_path,
            clothing_image_path=clothing_image_path,
            clothing_description=clothing_desc,
            size_analysis=None,
            clothing_info=clothing_info
        )
        
        formatted = generator.format_tryon_result(result)
        
        generated_image_path = result.get('generated_image_path', '')
        generated_image_base64 = ''
        generated_image_url = ''
        
        if generated_image_path and os.path.exists(generated_image_path):
            generated_image_base64 = get_image_base64(generated_image_path)
            filename = os.path.basename(generated_image_path)
            generated_image_url = f'/output/{filename}'
        
        clothing_image_url = ''
        clothing_image_base64 = ''
        if clothing_image_path and os.path.exists(clothing_image_path):
            clothing_image_base64 = get_image_base64(clothing_image_path)
            clothing_filename = os.path.basename(clothing_image_path)
            clothing_image_url = f'/uploads/{clothing_filename}'
        
        return jsonify({
            'success': result.get('success', False),
            'formatted': formatted,
            'result': result,
            'clothing_info': clothing_info,
            'generated_image_path': generated_image_path,
            'generated_image_url': generated_image_url,
            'generated_image_base64': generated_image_base64,
            'clothing_image_url': clothing_image_url,
            'clothing_image_base64': clothing_image_base64,
            'image_generation_message': result.get('image_generation_message', '')
        })
        
    except Exception as e:
        return jsonify({
            'success': False,
            'error': f'虚拟试穿失败：{str(e)}'
        })


@app.route('/recommend', methods=['POST'])
def recommend():
    try:
        data = request.get_json()
        
        preferences = {
            'gender': data.get('gender', ''),
            'season': data.get('season', ''),
            'style': data.get('style', ''),
            'color': data.get('color', ''),
            'clothing_type': data.get('clothing_type', ''),
            'budget': data.get('budget', ''),
            'description': data.get('description', '')
        }
        
        result, recommendations = recommend_clothing(preferences)
        
        return jsonify({
            'success': result.get('success', False),
            'recommendations': recommendations,
            'result': result
        })
        
    except Exception as e:
        return jsonify({
            'success': False,
            'error': f'推荐失败：{str(e)}'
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
    print("[*] 新增功能：")
    print("   - 🎁 智能衣服推荐系统")
    print("   - 📷 支持上传衣服图片")
    print("   - 🛒 推荐衣服一键试穿")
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
