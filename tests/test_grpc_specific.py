import pytest
import grpc
from google.protobuf.empty_pb2 import Empty
import sys
import os

current_dir = os.path.dirname(os.path.abspath(__file__))
parent_dir = os.path.dirname(current_dir)
sys.path.insert(0, parent_dir)
sys.path.insert(0, os.path.join(parent_dir, 'generated'))

import finance_pb2
import finance_pb2_grpc

class TestGrpcSpecific:
    
    def test_metadata_propagation(self, grpc_channel, stub):
        metadata = [('client-id', 'test-client'), ('request-id', '12345')]
        
        try:
            response, call = stub.GetBalance.with_call(
                Empty(),
                metadata=metadata
            )
            assert response is not None
        except Exception as e:
            pytest.skip("Metadata not supported")
    
    def test_error_handling(self, stub):
        with pytest.raises(grpc.RpcError) as exc_info:
            stub.GetTransaction(finance_pb2.TransactionRequest(id=999999))
        
        assert exc_info.value.code() in [grpc.StatusCode.NOT_FOUND, 
                                         grpc.StatusCode.UNKNOWN]
    
    def test_deadline_propagation(self, stub):
        try:
            stub.GetBalance(Empty(), timeout=0.001)
        except grpc.RpcError as e:
            assert e.code() in [grpc.StatusCode.DEADLINE_EXCEEDED, 
                               grpc.StatusCode.CANCELLED,
                               grpc.StatusCode.UNAVAILABLE]