import gradio as gr
import shutil
from pathlib import Path
import uuid
import sys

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
        return "❌ 请先上传您的全身照片", None
    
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
            return message, {"image_path": image_path, "user_info": user_info}
        else:
            return message, None
            
    except Exception as e:
        return f"❌ 检测过程中出现错误：{str(e)}", None


def step2_analyze(session_data):
    if session_data is None:
        return "❌ 请先通过全身照检测"
    
    try:
        image_path = session_data.get("image_path")
        user_info = session_data.get("user_info", {})
        
        if image_path is None:
            return "❌ 未找到图片路径"
        
        result, formatted = analyze_clothing_size(image_path, user_info)
        return formatted
    except Exception as e:
        return f"❌ 尺码分析失败：{str(e)}"


def step3_tryon(session_data, clothing_input: str):
    if session_data is None:
        return "❌ 请先上传全身照"
    
    if not clothing_input or not clothing_input.strip():
        return "❌ 请输入衣服描述或链接"
    
    try:
        image_path = session_data.get("image_path")
        
        if image_path is None:
            return "❌ 未找到图片路径"
        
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
        session_data = gr.State(None)
        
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
            """
        )
        
        def on_detect(image, gender, height, weight, age):
            message, data = step1_detect(image, gender, height, weight, age)
            return message, data
        
        detect_btn.click(
            fn=on_detect,
            inputs=[image_input, gender_input, height_input, weight_input, age_input],
            outputs=[detect_result, session_data]
        )
        
        def on_analyze(data):
            return step2_analyze(data)
        
        analyze_btn.click(
            fn=on_analyze,
            inputs=[session_data],
            outputs=[size_result]
        )
        
        def on_tryon(data, text):
            return step3_tryon(data, text)
        
        tryon_btn.click(
            fn=on_tryon,
            inputs=[session_data, clothing_input],
            outputs=[tryon_result]
        )
    
    return demo


def main():
    print("=" * 60)
    print("🚀 正在启动 AI 虚拟试穿系统...")
    print("=" * 60)
    
    try:
        demo = create_ui()
        
        print("\n📋 系统配置：")
        print(f"   - 默认模型提供商：{config.DEFAULT_MODEL_PROVIDER}")
        print(f"   - 输出目录：{config.OUTPUT_DIR}")
        print(f"   - 临时目录：{config.TEMP_DIR}")
        
        print("\n🌐 正在启动 Web 服务器...")
        print("   请稍候，这可能需要几秒钟...\n")
        
        try:
            demo.launch(
                server_name="0.0.0.0",
                server_port=7860,
                share=True,
                show_error=True,
                quiet=False
            )
        except Exception as e1:
            print(f"⚠️  标准启动失败，尝试备用方式: {e1}")
            try:
                demo.launch(
                    server_name="127.0.0.1",
                    server_port=7860,
                    share=True,
                    show_error=True
                )
            except Exception as e2:
                print(f"⚠️  本地启动失败，尝试创建公开链接: {e2}")
                demo.launch(
                    share=True,
                    show_error=True
                )
                
    except KeyboardInterrupt:
        print("\n👋 用户中断，正在退出...")
        sys.exit(0)
    except Exception as e:
        print(f"\n❌ 启动失败: {e}")
        print("\n💡 建议：")
        print("   1. 尝试在干净的虚拟环境中运行")
        print("   2. 检查依赖是否正确安装")
        print("   3. 或使用命令行版本：python cli_demo.py")
        sys.exit(1)


if __name__ == "__main__":
    main()
