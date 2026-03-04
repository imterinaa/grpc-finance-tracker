import os
import sys
import subprocess

proto_dir = "proto"
generated_dir = "generated"

os.makedirs(generated_dir, exist_ok=True)

with open(os.path.join(generated_dir, "__init__.py"), "w") as f:
    f.write("# Generated gRPC files\n")

try:
    result = subprocess.run(['which', 'protoc'], capture_output=True, text=True)
    if result.returncode == 0:
        protoc_path = 'protoc'
        print(f"✅ Found system protoc: {result.stdout.strip()}")
    else:
        protoc_path = [sys.executable, '-m', 'grpc_tools.protoc']
        print("🔄 Using grpc_tools.protoc from Python")
except:
    protoc_path = [sys.executable, '-m', 'grpc_tools.protoc']

if isinstance(protoc_path, list):
    cmd = protoc_path + [
        f'-I{proto_dir}',
        f'--python_out={generated_dir}',
        f'--grpc_python_out={generated_dir}',
        f'{proto_dir}/finance.proto'
    ]
else:
    cmd = [
        protoc_path,
        f'-I{proto_dir}',
        f'--python_out={generated_dir}',
        f'--grpc_python_out={generated_dir}',
        f'{proto_dir}/finance.proto'
    ]

print(f"🔄 Running command: {' '.join(cmd) if isinstance(cmd, list) else cmd}")

try:
    if isinstance(cmd, list):
        result = subprocess.run(cmd, capture_output=True, text=True)
    else:
        result = subprocess.run(cmd, shell=True, capture_output=True, text=True)
    
    if result.returncode == 0:
        print("✅ Proto files generated successfully!")
        print(f"📁 Generated files in: {os.path.abspath(generated_dir)}")
        
        files = os.listdir(generated_dir)
        print("\n📄 Generated files:")
        for f in files:
            if f.endswith('.py'):
                print(f"   - {f}")
    else:
        print("❌ Error generating proto files:")
        print(result.stderr)
        
except Exception as e:
    print(f"❌ Error: {e}")
    sys.exit(1)

with open(os.path.join(generated_dir, "README.txt"), "w") as f:
    f.write("""
To import the generated files in your Python code, add this to your script:

import sys
import os
sys.path.append(os.path.join(os.path.dirname(__file__), 'generated'))

import finance_pb2
import finance_pb2_grpc
""")

print("\n📝 Next steps:")
print("   1. Check the generated files in 'generated' directory")
print("   2. Run the server: python3 server/server.py")
print("   3. Run the client: python3 client/cli_client.py")