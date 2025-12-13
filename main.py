"""
Wolfram Alpha 知识引擎问答系统
应用入口文件
"""

import logging
from config import validate_env, logger
from ui.interface import create_interface


def main():
    """应用入口"""
    # 验证环境变量
    validate_env()
    
    # 创建并启动界面
    logger.info("初始化 Gradio 界面")
    interface = create_interface()
    
    logger.info("启动 Web 服务")
    interface.launch(server_name="0.0.0.0", share=False)
    logger.info("Web 服务已关闭")


if __name__ == "__main__":
    main()