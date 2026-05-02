import gradio as gr
import shutil
from pathlib import Path
import uuid

from full_body_detector import validate_full_body_image
from size_analyzer import analyze_clothing_size
from tryon_generator import generate_virtual_tryon
from config import config


def save_uploaded_image(image) -> str:
    if image is None:
        raise ValueError("请先上传图片")
    
    temp_dir = Path(config.TEMP_DIR)
    temp_dir.mkdir(exist_ok=True)
    
    image_id = str(uuid.uuid4())
    
    if isinstance(image, str):
        src_path = Path(image)
        ext = src_path.suffix
        temp_path = temp_dir / f"{image_id}{ext}"
        shutil.copy2(image, temp_path)
        return str(temp_path)
    
    temp_path = temp_dir / f"{image_id}.png"
    image.save(temp_path)
    return str(temp_path)


def step1_detect(image, gender: str, height: str, weight: str, age: str):
    if image is None:
        return "❌ 请先上传您的全身照片", None, None
    
    try:
        image_path = save_uploaded_image(image)
        
        is_full_body, message, details = validate_full_body_image(image_path)
        
        user_info = {}
        if gender and gender != "不想透露":
            user_info["gender"] = gender
        if height and height.strip():
            try:
                h = float(height)
                if 100 < h < 250:
                    user_info["height"] = h
            except ValueError:
                pass
        if weight and weight.strip():
            try:
                w = float(weight)
                if 20 < w < 200:
                    user_info["weight"] = w
            except ValueError:
                pass
        if age and age.strip():
            try:
                a = int(age)
                if 0 < a < 120:
                    user_info["age"] = a
            except ValueError:
                pass
        
        if is_full_body:
            return message, image_path, user_info
        else:
            return message, None, None
            
    except Exception as e:
        return f"❌ 检测过程中出现错误：{str(e)}", None, None


def step2_analyze(image_path, user_info):
    if image_path is None:
        return "❌ 请先通过全身照检测"
    
    try:
        result, formatted = analyze_clothing_size(image_path, user_info)
        return formatted
    except Exception as e:
        return f"❌ 尺码分析失败：{str(e)}"


def step3_tryon(image_path, clothing_input: str):
    if image_path is None:
        return "❌ 请先上传全身照"
    
    if not clothing_input or not clothing_input.strip():
        return "❌ 请输入衣服描述或链接"
    
    try:
        result, formatted, clothing_info = generate_virtual_tryon(
            person_image_path=image_path,
            clothing_input=clothing_input,
            size_analysis=None
        )
        
        clothing_desc = ""
        if clothing_info and clothing_info.get("success"):
            name = clothing_info.get("clothing_name", "")
            type_ = clothing_info.get("clothing_type", "")
            color = clothing_info.get("clothing_color", "")
            style = clothing_info.get("clothing_style", "")
            
            info_parts = []
            if name:
                info_parts.append(f"名称：{name}")
            if type_:
                info_parts.append(f"类型：{type_}")
            if color:
                info_parts.append(f"颜色：{color}")
            if style:
                info_parts.append(f"风格：{style}")
            
            if info_parts:
                clothing_desc = "📋 解析的衣服信息：\n" + "\n".join([f"   • {p}" for p in info_parts])
        
        if clothing_desc:
            full_result = clothing_desc + "\n\n" + formatted
        else:
            full_result = formatted
        
        return full_result
    except Exception as e:
        return f"❌ 虚拟试穿失败：{str(e)}"


def create_ui():
    with gr.Blocks(title="AI 虚拟试穿系统", theme=gr.themes.Soft()) as demo:
        saved_image_path = gr.State(None)
        saved_user_info = gr.State({})
        
        gr.Markdown(
            """
            # 👗 AI 虚拟试穿系统
            ## 智能尺码分析与虚拟试穿体验
            
            上传您的全身照片，AI 将为您分析合适的服装尺码，并生成虚拟试穿效果！
            """
        )
        
        with gr.Tab("步骤 1：上传并检测照片"):
            gr.Markdown("### 📸 第一步：上传您的全身照片")
            gr.Markdown("请上传一张包含从头到脚完整身体的照片，然后点击检测按钮。")
            
            with gr.Row():
                with gr.Column():
                    image_input = gr.Image(
                        label="上传全身照",
                        type="pil",
                        height=400
                    )
                    
                    gr.Markdown("#### 补充信息（可选，帮助更准确分析）")
                    
                    gender_input = gr.Dropdown(
                        label="性别",
                        choices=["男", "女", "不想透露"],
                        value="不想透露"
                    )
                    
                    with gr.Row():
                        height_input = gr.Textbox(
                            label="身高 (cm)",
                            placeholder="例如：175"
                        )
                        weight_input = gr.Textbox(
                            label="体重 (kg)",
                            placeholder="例如：70"
                        )
                    
                    age_input = gr.Textbox(
                        label="年龄",
                        placeholder="例如：25"
                    )
                    
                    detect_btn = gr.Button(
                        "🔍 检测全身照",
                        variant="primary",
                        size="lg"
                    )
                
                with gr.Column():
                    detect_result = gr.Textbox(
                        label="检测结果",
                        value="请上传照片并点击检测按钮",
                        lines=10
                    )
        
        with gr.Tab("步骤 2：尺码分析"):
            gr.Markdown("### 📏 第二步：AI 尺码分析")
            gr.Markdown("通过全身照检测后，点击下方按钮进行尺码分析。")
            
            analyze_btn = gr.Button(
                "🧠 开始分析尺码",
                variant="primary",
                size="lg"
            )
            
            size_result = gr.Textbox(
                label="尺码分析结果",
                lines=20
            )
        
        with gr.Tab("步骤 3：虚拟试穿"):
            gr.Markdown("### 👕 第三步：虚拟试穿")
            gr.Markdown("输入您想试穿的衣服描述或电商链接，点击生成试穿效果。")
            
            clothing_input = gr.Textbox(
                label="衣服描述或链接",
                placeholder="例如：一件蓝色休闲衬衫，或者粘贴淘宝/京东等电商链接",
                lines=4
            )
            
            tryon_btn = gr.Button(
                "✨ 生成虚拟试穿效果",
                variant="primary",
                size="lg"
            )
            
            tryon_result = gr.Textbox(
                label="虚拟试穿效果",
                lines=25
            )
        
        gr.Markdown(
            """
            ---
            ### 💡 使用说明
            
            1. **上传照片**：上传一张清晰的全身照，确保从头到脚都在照片中
            2. **检测验证**：在「步骤 1」中点击「检测全身照」按钮验证照片
            3. **尺码分析**：检测通过后，在「步骤 2」中点击「开始分析尺码」获取推荐
            4. **虚拟试穿**：在「步骤 3」中输入衣服描述或电商链接，点击生成试穿效果
            
            ### 🔧 支持的国产大模型
            
            - **通义千问 (阿里云)** - 推荐，支持视觉分析
            - **智谱 AI** - 支持视觉分析
            - **文心一言 (百度)**
            - **星火大模型 (科大讯飞)**
            
            ### ⚠️ 注意事项
            
            - 请确保上传的是真实的全身照
            - 尺码分析仅供参考，实际请以商品尺码表为准
            - 虚拟试穿效果为 AI 生成的描述，可能与实际效果有差异
            """
        )
        
        def on_detect(image, gender, height, weight, age):
            message, img_path, user_info = step1_detect(image, gender, height, weight, age)
            return message, img_path, user_info
        
        detect_btn.click(
            fn=on_detect,
            inputs=[image_input, gender_input, height_input, weight_input, age_input],
            outputs=[detect_result, saved_image_path, saved_user_info]
        )
        
        def on_analyze(img_path, user_info):
            return step2_analyze(img_path, user_info)
        
        analyze_btn.click(
            fn=on_analyze,
            inputs=[saved_image_path, saved_user_info],
            outputs=[size_result]
        )
        
        def on_tryon(img_path, clothing_text):
            return step3_tryon(img_path, clothing_text)
        
        tryon_btn.click(
            fn=on_tryon,
            inputs=[saved_image_path, clothing_input],
            outputs=[tryon_result]
        )
    
    return demo


def main():
    demo = create_ui()
    demo.launch(
        server_name="127.0.0.1",
        server_port=7860,
        share=False,
        show_error=True
    )


if __name__ == "__main__":
    main()
