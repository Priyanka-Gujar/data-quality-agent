# verify_setup.py
import sys
import importlib

print("=" * 50)
print("VERIFICATION REPORT")
print("=" * 50)
print(f"\nPython version: {sys.version}")
print(f"Python location: {sys.executable}")

# Check core dependencies
dependencies = [
    ('pandas', 'pandas'),
    ('numpy', 'numpy'),
    ('pydantic', 'pydantic'),
    ('anthropic', 'anthropic')
]

all_good = True
for package_name, import_name in dependencies:
    try:
        module = importlib.import_module(import_name)
        version = getattr(module, '__version__', 'unknown')
        print(f"✓ {package_name:15} {version}")
    except ImportError as e:
        print(f"✗ {package_name:15} NOT INSTALLED")
        print(f"  Error: {e}")
        all_good = False

# Check our modules
print("\nProject modules:")
module_checks = [
    ('models', 'models.py'),
    ('profiling_agent', 'profiling_agent.py'),
    ('repair_agent', 'repair_agent.py'),
    ('coordinator', 'coordinator.py')
]

for module_name, filename in module_checks:
    try:
        importlib.import_module(module_name)
        print(f"✓ {filename}")
    except Exception as e:
        print(f"✗ {filename} - {e}")
        all_good = False

print("\n" + "=" * 50)
if all_good:
    print("✅ ALL CHECKS PASSED! Ready to go!")
else:
    print("⚠️  Some issues detected. Check errors above.")
print("=" * 50)