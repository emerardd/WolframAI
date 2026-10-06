"""Run the local application; networking and UI imports happen here."""

import argparse
import logging

import httpx

from config import Settings
from services.engine import QueryEngine
from services.llm import LanguageModel
from services.wolfram import WolframClient


def main():
    parser = argparse.ArgumentParser(description="WolframAI 可追溯计算问答")
    parser.add_argument("--demo", action="store_true", help="使用固定演示数据，无需密钥或外部 API")
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")
    # Request URLs can contain the Wolfram AppID, so keep transport logs quiet.
    logging.getLogger("httpx").setLevel(logging.WARNING)
    logging.getLogger("httpcore").setLevel(logging.WARNING)
    settings = Settings.from_env()
    from ui.interface import create_interface

    with httpx.Client() as client:
        if args.demo:
            from services.demo import DemoEngine

            engine = DemoEngine()
        else:
            engine = QueryEngine(
                WolframClient(settings, client), LanguageModel(settings, client), settings
            )
        create_interface(engine, settings, demo_mode=args.demo).launch(
            server_name=settings.server_host,
            server_port=settings.server_port,
            share=settings.share_gradio,
            run_history=False,
        )


if __name__ == "__main__":
    main()
