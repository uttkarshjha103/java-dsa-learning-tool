#!/usr/bin/env python3
"""
Test Environment Manager

Manages test environments including database setup, cleanup, and configuration.
"""

import os
import sys
import argparse
import subprocess
from typing import Dict, List
import time


class TestEnvironmentManager:
    """Manage test environments for CI/CD"""
    
    def __init__(self, env_type: str = "ci"):
        self.env_type = env_type
        self.services = {
            "mongodb": {
                "image": "mongo:7.0",
                "port": 27017,
                "health_check": "mongosh --eval 'db.adminCommand({ping: 1})'"
            },
            "redis": {
                "image": "redis:7-alpine",
                "port": 6379,
                "health_check": "redis-cli ping"
            }
        }
    
    def setup_environment(self) -> bool:
        """Set up test environment"""
        print(f"Setting up {self.env_type} test environment...")
        
        # Check Docker availability
        if not self._check_docker():
            print("❌ Docker is not available")
            return False
        
        # Start services
        for service_name, config in self.services.items():
            if not self._start_service(service_name, config):
                print(f"❌ Failed to start {service_name}")
                return False
        
        # Wait for services to be healthy
        if not self._wait_for_services():
            print("❌ Services did not become healthy")
            return False
        
        # Initialize databases
        if not self._initialize_databases():
            print("❌ Failed to initialize databases")
            return False
        
        print("✅ Test environment ready")
        return True
    
    def teardown_environment(self) -> bool:
        """Tear down test environment"""
        print(f"Tearing down {self.env_type} test environment...")
        
        for service_name in self.services.keys():
            self._stop_service(service_name)
        
        print("✅ Test environment cleaned up")
        return True
    
    def _check_docker(self) -> bool:
        """Check if Docker is available"""
        try:
            result = subprocess.run(
                ["docker", "--version"],
                capture_output=True,
                text=True,
                timeout=5
            )
            return result.returncode == 0
        except Exception as e:
            print(f"Error checking Docker: {e}")
            return False
    
    def _start_service(self, service_name: str, config: Dict) -> bool:
        """Start a Docker service"""
        print(f"Starting {service_name}...")
        
        try:
            # Check if container already exists
            check_cmd = ["docker", "ps", "-a", "-q", "-f", f"name={service_name}"]
            result = subprocess.run(check_cmd, capture_output=True, text=True)
            
            if result.stdout.strip():
                # Container exists, remove it
                subprocess.run(["docker", "rm", "-f", service_name], capture_output=True)
            
            # Start new container
            cmd = [
                "docker", "run", "-d",
                "--name", service_name,
                "-p", f"{config['port']}:{config['port']}",
                config["image"]
            ]
            
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
            
            if result.returncode != 0:
                print(f"Error starting {service_name}: {result.stderr}")
                return False
            
            print(f"✅ {service_name} started")
            return True
            
        except Exception as e:
            print(f"Error starting {service_name}: {e}")
            return False
    
    def _stop_service(self, service_name: str) -> bool:
        """Stop a Docker service"""
        try:
            subprocess.run(
                ["docker", "stop", service_name],
                capture_output=True,
                timeout=10
            )
            subprocess.run(
                ["docker", "rm", service_name],
                capture_output=True,
                timeout=10
            )
            return True
        except Exception as e:
            print(f"Error stopping {service_name}: {e}")
            return False
    
    def _wait_for_services(self, timeout: int = 60) -> bool:
        """Wait for all services to be healthy"""
        print("Waiting for services to be healthy...")
        
        start_time = time.time()
        
        for service_name, config in self.services.items():
            while time.time() - start_time < timeout:
                if self._check_service_health(service_name, config):
                    print(f"✅ {service_name} is healthy")
                    break
                time.sleep(2)
            else:
                print(f"❌ {service_name} health check timeout")
                return False
        
        return True
    
    def _check_service_health(self, service_name: str, config: Dict) -> bool:
        """Check if a service is healthy"""
        try:
            cmd = ["docker", "exec", service_name] + config["health_check"].split()
            result = subprocess.run(
                cmd,
                capture_output=True,
                timeout=5
            )
            return result.returncode == 0
        except Exception:
            return False
    
    def _initialize_databases(self) -> bool:
        """Initialize databases with test data"""
        print("Initializing databases...")
        
        try:
            # MongoDB initialization
            mongo_init = """
            use phishing_detection_test;
            db.createCollection('scans');
            db.createCollection('feedback');
            db.createCollection('threat_indicators');
            """
            
            subprocess.run(
                ["docker", "exec", "-i", "mongodb", "mongosh"],
                input=mongo_init.encode(),
                capture_output=True,
                timeout=10
            )
            
            print("✅ Databases initialized")
            return True
            
        except Exception as e:
            print(f"Error initializing databases: {e}")
            return False
    
    def get_environment_config(self) -> Dict:
        """Get environment configuration"""
        return {
            "MONGODB_URL": "mongodb://localhost:27017",
            "REDIS_URL": "redis://localhost:6379",
            "GEMINI_API_KEY": "test_key_for_ci",
            "MISP_URL": "http://test-misp.local",
            "MISP_API_KEY": "test_misp_key",
            "OTX_API_KEY": "test_otx_key",
            "ENVIRONMENT": self.env_type
        }
    
    def export_environment_variables(self) -> None:
        """Export environment variables"""
        config = self.get_environment_config()
        
        for key, value in config.items():
            os.environ[key] = value
            print(f"export {key}={value}")


def main():
    parser = argparse.ArgumentParser(description='Manage test environments')
    parser.add_argument(
        'action',
        choices=['setup', 'teardown', 'config'],
        help='Action to perform'
    )
    parser.add_argument(
        '--env',
        default='ci',
        choices=['ci', 'local', 'staging'],
        help='Environment type'
    )
    
    args = parser.parse_args()
    
    manager = TestEnvironmentManager(env_type=args.env)
    
    if args.action == 'setup':
        success = manager.setup_environment()
        sys.exit(0 if success else 1)
    
    elif args.action == 'teardown':
        success = manager.teardown_environment()
        sys.exit(0 if success else 1)
    
    elif args.action == 'config':
        manager.export_environment_variables()
        sys.exit(0)


if __name__ == "__main__":
    main()
