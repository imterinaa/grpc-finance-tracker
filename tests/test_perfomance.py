import pytest
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
import statistics
import sys
import os
import grpc

current_dir = os.path.dirname(os.path.abspath(__file__))
parent_dir = os.path.dirname(current_dir)
sys.path.insert(0, parent_dir)
sys.path.insert(0, os.path.join(parent_dir, 'generated'))

import finance_pb2

@pytest.mark.slow
class TestPerformance:
    
    def test_bulk_transaction_creation(self, stub):
        start_time = time.time()
        count = 5
        
        successes = []
        for i in range(count):
            try:
                trans = finance_pb2.Transaction(
                    type=finance_pb2.EXPENSE,
                    amount=100.0,
                    description=f"Bulk test {i}",
                    account="Main"
                )
                response = stub.AddTransaction(trans)
                successes.append(response.success)
                time.sleep(0.05)
            except Exception as e:
                print(f"Error: {e}")
                successes.append(False)
        
        end_time = time.time()
        duration = end_time - start_time
        
        print(f"\n⏱️  Created {count} transactions in {duration:.2f} seconds")
        print(f"   Average: {duration/count*1000:.2f} ms per transaction")
        
        assert all(successes)
        assert len(successes) == count
    
    def test_parallel_requests(self, stub):
        def make_request(i):
            try:
                trans = finance_pb2.Transaction(
                    type=finance_pb2.EXPENSE,
                    amount=float(i),
                    description=f"Parallel {i}",
                    account="Main"
                )
                start = time.time()
                response = stub.AddTransaction(trans)
                end = time.time()
                return end - start, response.success
            except Exception as e:
                return 0, False
        
        times = []
        successes = []
        
        with ThreadPoolExecutor(max_workers=3) as executor:
            futures = [executor.submit(make_request, i) for i in range(3)]
            for future in as_completed(futures):
                req_time, success = future.result()
                times.append(req_time)
                successes.append(success)
        
        assert all(successes)
        assert len(times) == 3
        assert all(t > 0 for t in times)
        
        print(f"\n⏱️  Parallel requests stats:")
        print(f"   Min: {min(times)*1000:.2f} ms")
        print(f"   Max: {max(times)*1000:.2f} ms")
        if len(times) > 1:
            print(f"   Avg: {statistics.mean(times)*1000:.2f} ms")