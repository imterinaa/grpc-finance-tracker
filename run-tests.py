#!/usr/bin/env python3
import os
import sys
import pytest

if __name__ == "__main__":
    project_root = os.path.dirname(os.path.abspath(__file__))
    sys.path.insert(0, project_root)
    
    args = [
        "tests/",
        "-v",
        "--cov=server",
        "--cov=client", 
        "--cov-report=term",
        "--cov-report=html",
        "-p no:cacheprovider"
    ]

    if len(sys.argv) > 1:
        args = sys.argv[1:]
    
    sys.exit(pytest.main(args))