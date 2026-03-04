import sys
import os
from datetime import datetime, timedelta

current_dir = os.path.dirname(os.path.abspath(__file__))
parent_dir = os.path.dirname(current_dir)
sys.path.insert(0, parent_dir)
sys.path.insert(0, os.path.join(parent_dir, 'generated'))

import grpc
import finance_pb2
import finance_pb2_grpc

# Константы
TEST_TIMEOUT = 5
DEFAULT_AMOUNT = 100.0