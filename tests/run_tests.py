#!/usr/bin/env python3
"""
Test runner for CellFrame Node Python Plugin
Automatically manages virtual environment and dependencies
"""
import os
import sys
import subprocess
import argparse
import venv
from pathlib import Path


class VirtualEnvManager:
    """Manages virtual environment for testing"""
    
    def __init__(self, tests_dir):
        self.tests_dir = Path(tests_dir)
        self.venv_dir = self.tests_dir / "venv_tests"
        self.requirements_file = self.tests_dir / "requirements-test.txt"
        
        # Platform-specific paths
        if sys.platform == "win32":
            self.venv_python = self.venv_dir / "Scripts" / "python.exe"
            self.venv_pip = self.venv_dir / "Scripts" / "pip.exe"
        else:
            self.venv_python = self.venv_dir / "bin" / "python"
            self.venv_pip = self.venv_dir / "bin" / "pip"
    
    def create_venv(self):
        """Create virtual environment"""
        if self.venv_dir.exists():
            print(f"📁 Virtual environment already exists at {self.venv_dir}")
            return True
        
        print(f"🔧 Creating virtual environment at {self.venv_dir}")
        try:
            venv.create(self.venv_dir, with_pip=True)
            print("✅ Virtual environment created successfully")
            return True
        except Exception as e:
            print(f"❌ Failed to create virtual environment: {e}")
            return False
    
    def install_dependencies(self):
        """Install test dependencies in virtual environment"""
        if not self.requirements_file.exists():
            print(f"❌ Requirements file not found: {self.requirements_file}")
            return False
        
        print("📦 Installing test dependencies in virtual environment...")
        
        # First upgrade pip with live output
        print("🔄 Upgrading pip...")
        cmd = [str(self.venv_python), "-m", "pip", "install", "--upgrade", "pip"]
        result = self.run_venv_command(cmd, capture_output=False)
        
        if result.returncode != 0:
            print(f"⚠️  Warning: Failed to upgrade pip")
        else:
            print("✅ Pip upgraded successfully")
        
        # Install requirements with live output
        print(f"🔄 Installing dependencies from {self.requirements_file.name}...")
        cmd = [str(self.venv_python), "-m", "pip", "install", "-r", str(self.requirements_file)]
        result = self.run_venv_command(cmd, capture_output=False)
        
        if result.returncode != 0:
            print(f"❌ Failed to install dependencies")
            return False
        
        print("✅ Dependencies installed successfully")
        return True
    
    def run_venv_command(self, command, cwd=None, capture_output=True, text=True):
        """Run command in virtual environment context"""
        if cwd is None:
            cwd = self.tests_dir
        
        # Set environment variables for virtual environment
        env = os.environ.copy()
        env["VIRTUAL_ENV"] = str(self.venv_dir)
        env["PATH"] = f"{self.venv_dir / 'bin'}:{env.get('PATH', '')}"
        
        try:
            if isinstance(command, list):
                result = subprocess.run(
                    command,
                    cwd=cwd,
                    env=env,
                    capture_output=capture_output,
                    text=text
                )
            else:
                result = subprocess.run(
                    command,
                    shell=True,
                    cwd=cwd,
                    env=env,
                    capture_output=capture_output,
                    text=text
                )
            return result
        except Exception as e:
            # Create a mock result object for errors
            class MockResult:
                def __init__(self, error):
                    self.returncode = -1
                    self.stdout = ""
                    self.stderr = str(error)
            return MockResult(e)
    
    def setup(self):
        """Setup virtual environment and install dependencies"""
        print("🚀 Setting up testing environment...")
        
        if not self.create_venv():
            return False
        
        if not self.install_dependencies():
            return False
        
        print("✅ Testing environment ready!")
        return True


class TestRunner:
    """Test runner with virtual environment support"""
    
    def __init__(self, venv_manager):
        self.venv = venv_manager
    
    def run_tests(self, test_type="all", verbose=False, coverage=False, markers=None):
        """Run tests with specified configuration"""
        print(f"🧪 Running {test_type} tests...")
        
        # Base pytest command using virtual environment python
        cmd = [str(self.venv.venv_python), "-m", "pytest"]
        
        # Add test paths based on type
        if test_type == "unit":
            cmd.append("unit")
        elif test_type == "integration":
            cmd.append("integration")
        elif test_type == "performance":
            cmd.append("performance")
        elif test_type == "all":
            cmd.extend(["unit", "integration"])
        
        # Add verbose flag
        if verbose:
            cmd.append("-v")
        
        # Add coverage (adjusted paths)
        if coverage:
            cmd.extend([
                "--cov=../python-cellframe/cellframe",
                "--cov=../python-dap/dap", 
                "--cov=../src",
                "--cov-report=html:coverage_html",
                "--cov-report=term-missing",
                "--cov-report=xml:coverage.xml"
            ])
        
        # Add markers
        if markers:
            cmd.extend(["-m", markers])
        
        # Add output formatting
        cmd.extend([
            "--tb=short",
            "--color=yes",
            "--junitxml=junit.xml",
            "--disable-warnings"
        ])
        
        # Run tests
        result = self.venv.run_venv_command(cmd, capture_output=False)
        
        return result.returncode == 0
    
    def run_linting(self):
        """Run code linting"""
        print("🔍 Running code linting...")
        
        success = True
        
        # Run flake8
        print("  Running flake8...")
        cmd = [str(self.venv.venv_python), "-m", "flake8", 
               "../python-cellframe/cellframe", "../python-dap/dap", "../src/"]
        result = self.venv.run_venv_command(cmd)
        
        if result.returncode != 0:
            print(f"❌ Flake8 failed:")
            print(result.stdout)
            success = False
        else:
            print("✅ Flake8 passed")
        
        # Run mypy
        print("  Running mypy...")
        cmd = [str(self.venv.venv_python), "-m", "mypy", 
               "../python-cellframe/cellframe", "--ignore-missing-imports"]
        result = self.venv.run_venv_command(cmd)
        
        if result.returncode != 0:
            print(f"⚠️  MyPy warnings:")
            print(result.stdout)
        else:
            print("✅ MyPy passed")
        
        print("✅ Linting completed")
        return success
    
    def run_security_checks(self):
        """Run security checks"""
        print("🔒 Running security checks...")
        
        # Check for known security issues
        cmd = [str(self.venv.venv_python), "-m", "pip", "check"]
        result = self.venv.run_venv_command(cmd)
        
        if result.returncode != 0:
            print(f"⚠️  Dependency issues:")
            print(result.stdout)
        else:
            print("✅ No dependency issues found")
        
        print("✅ Security checks completed")
        return True
    
    def generate_test_report(self):
        """Generate comprehensive test report"""
        print("📊 Generating test report...")
        
        # Create report directory
        report_dir = Path("reports")
        report_dir.mkdir(parents=True, exist_ok=True)
        
        # Generate HTML report with coverage
        cmd = [str(self.venv.venv_python), "-m", "pytest", 
               "unit", "integration", 
               "--html=reports/report.html", 
               "--self-contained-html",
               "--cov=../python-cellframe/cellframe",
               "--cov=../python-dap/dap", 
               "--cov=../src",
               "--cov-report=html:reports/coverage_html",
               "--junitxml=reports/junit.xml"]
        
        result = self.venv.run_venv_command(cmd)
        
        if result.returncode == 0:
            print("✅ Test report generated:")
            print(f"  📄 HTML Report: {report_dir}/report.html")
            print(f"  📈 Coverage Report: {report_dir}/coverage_html/index.html")
            print(f"  📋 JUnit XML: {report_dir}/junit.xml")
        else:
            print(f"❌ Failed to generate report")
            print(result.stderr)
        
        return result.returncode == 0


def main():
    """Main test runner"""
    parser = argparse.ArgumentParser(description="Run tests for CellFrame Node Python Plugin")
    parser.add_argument(
        "--type",
        choices=["unit", "integration", "performance", "all"],
        default="all",
        help="Type of tests to run"
    )
    parser.add_argument(
        "--verbose", "-v",
        action="store_true",
        help="Verbose output"
    )
    parser.add_argument(
        "--coverage", "-c",
        action="store_true",
        help="Generate coverage report"
    )
    parser.add_argument(
        "--markers", "-m",
        help="Run tests with specific markers"
    )
    parser.add_argument(
        "--setup-only",
        action="store_true",
        help="Only setup virtual environment and install dependencies"
    )
    parser.add_argument(
        "--lint",
        action="store_true",
        help="Run linting"
    )
    parser.add_argument(
        "--security",
        action="store_true",
        help="Run security checks"
    )
    parser.add_argument(
        "--report",
        action="store_true",
        help="Generate comprehensive test report"
    )
    parser.add_argument(
        "--all-checks",
        action="store_true",
        help="Run all checks (tests, linting, security, report)"
    )
    parser.add_argument(
        "--clean",
        action="store_true",
        help="Clean virtual environment and start fresh"
    )
    
    args = parser.parse_args()
    
    # Get current script directory (tests directory)
    tests_dir = Path(__file__).parent.absolute()
    
    print("🚀 CellFrame Node Python Plugin Test Runner")
    print("=" * 60)
    print(f"📁 Tests directory: {tests_dir}")
    
    # Initialize virtual environment manager
    venv_manager = VirtualEnvManager(tests_dir)
    
    # Clean virtual environment if requested
    if args.clean:
        if venv_manager.venv_dir.exists():
            print(f"🧹 Cleaning virtual environment at {venv_manager.venv_dir}")
            import shutil
            shutil.rmtree(venv_manager.venv_dir)
            print("✅ Virtual environment cleaned")
    
    # Setup virtual environment
    if not venv_manager.setup():
        print("❌ Failed to setup testing environment")
        sys.exit(1)
    
    # If setup-only requested, exit here
    if args.setup_only:
        print("✅ Environment setup completed")
        sys.exit(0)
    
    # Initialize test runner
    test_runner = TestRunner(venv_manager)
    
    success = True
    
    # Run linting if requested
    if args.lint or args.all_checks:
        success = test_runner.run_linting() and success
    
    # Run security checks if requested
    if args.security or args.all_checks:
        success = test_runner.run_security_checks() and success
    
    # Run tests (default action unless only specific checks requested)
    if not args.lint and not args.security and not args.report:
        success = test_runner.run_tests(
            test_type=args.type,
            verbose=args.verbose,
            coverage=args.coverage,
            markers=args.markers
        ) and success
    elif args.all_checks:
        success = test_runner.run_tests(
            test_type=args.type,
            verbose=args.verbose,
            coverage=True,  # Always use coverage for all-checks
            markers=args.markers
        ) and success
    
    # Generate report if requested
    if args.report or args.all_checks:
        success = test_runner.generate_test_report() and success
    
    print("=" * 60)
    if success:
        print("✅ All checks passed!")
        print(f"🎯 Virtual environment: {venv_manager.venv_dir}")
        sys.exit(0)
    else:
        print("❌ Some checks failed!")
        print(f"🔧 Virtual environment: {venv_manager.venv_dir}")
        sys.exit(1)


if __name__ == "__main__":
    main() 