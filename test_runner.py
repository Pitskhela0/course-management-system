import os
import sys
import django
from django.conf import settings
from django.test.utils import get_runner


def setup_django():
    """Set up Django for testing"""
    os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'course_management.settings')
    django.setup()


def run_tests():
    print("Day 5 - Unit Testing & Code Quality")
    print("=" * 50)

    # Check if test files exist
    test_files = ['tests/test_unit.py', 'tests/test_integration.py']

    for test_file in test_files:
        if not os.path.exists(test_file):
            print(f"Missing: {test_file}")
            print("Please create the test files first.")
            return False

    print("Test files found")

    # Create tests directory and __init__.py if needed
    if not os.path.exists('tests'):
        os.makedirs('tests')

    if not os.path.exists('tests/__init__.py'):
        with open('tests/__init__.py', 'w') as f:
            f.write('# Tests package\n')

    # Setup Django
    try:
        setup_django()
        print("Django configured successfully")
    except Exception as e:
        print(f"Django setup failed: {e}")
        return False

    # Get Django test runner
    TestRunner = get_runner(settings)
    test_runner = TestRunner(verbosity=2, interactive=False)

    print("\nRunning Unit Tests...")
    print("-" * 30)

    # Run unit tests
    try:
        unit_failures = test_runner.run_tests(['tests.test_unit'])
        if unit_failures == 0:
            print("Unit tests passed")
        else:
            print(f"Unit tests failed: {unit_failures} failures")
            return False
    except Exception as e:
        print(f"Error running unit tests: {e}")
        return False

    print("\nRunning Integration Tests...")
    print("-" * 35)

    # Run integration tests
    try:
        integration_failures = test_runner.run_tests(['tests.test_integration'])
        if integration_failures == 0:
            print("Integration tests passed")
        else:
            print(f"Integration tests failed: {integration_failures} failures")
            return False
    except Exception as e:
        print(f"Error running integration tests: {e}")
        return False

    print("\n" + "=" * 50)
    print("ALL TESTS PASSED!")
    print("=" * 50)

    return True


if __name__ == "__main__":
    success = run_tests()
    sys.exit(0 if success else 1)
