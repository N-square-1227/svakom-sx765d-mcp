from setuptools import setup, find_packages

setup(
    name="svakom-sx765d-mcp",
    version="1.0.0",
    packages=find_packages(),
    install_requires=[
        "mcp>=1.13.0",
        "websockets>=14.0",
    ],
    entry_points={
        "console_scripts": [
            "svakom-sx765d=svakom_mcp:main",
        ],
    },
    author="svakom-community",
    description="SVAKOM SX765D 吻雀 Pro 远程控制 MCP - 支持吮吸、震动、双通道和停止功能",
    long_description=open("README.md", encoding="utf-8").read(),
    long_description_content_type="text/markdown",
    python_requires=">=3.10",
    url="https://github.com/svakom-community/svakom-sx765d-mcp",
    classifiers=[
        "Programming Language :: Python :: 3",
        "License :: OSI Approved :: MIT License",
    ],
)