#!/usr/bin/env python3
"""
Git Repository Poem Validator

This script validates that a git repository follows the progressive poem structure:
- Test 1: 1 commit with poem.txt containing 1 stanza (4 lines)
- Test 2: 2 commits with poem.txt containing 2 stanzas (8 lines)
- ...
- Test 8: 8 commits with poem.txt containing 8 stanzas (32 lines)

Each test is progressive and mutually exclusive, so test history is tracked
in a separate file to remember which tests have already passed.
"""

import subprocess
import json
import os
import sys
from typing import List, Dict, Optional


class GitRepoValidator:
    def __init__(self):
        self.script_name = "validate_repo.py"
        self.history_file = ".test_history.json"
        self.poem_file = "poem.txt"
        
    def load_test_history(self) -> Dict[str, bool]:
        """Load the test history from file."""
        if not os.path.exists(self.history_file):
            return {}
        try:
            with open(self.history_file, 'r') as f:
                return json.load(f)
        except (json.JSONDecodeError, IOError):
            return {}
    
    def save_test_history(self, history: Dict[str, bool]) -> None:
        """Save the test history to file."""
        try:
            with open(self.history_file, 'w') as f:
                json.dump(history, f, indent=2)
        except IOError as e:
            print(f"Warning: Could not save test history: {e}")
    
    def run_git_command(self, args: List[str]) -> str:
        """Run a git command and return the output."""
        try:
            result = subprocess.run(['git'] + args, capture_output=True, text=True, check=True)
            return result.stdout.strip()
        except subprocess.CalledProcessError as e:
            raise RuntimeError(f"Git command failed: {e.stderr.strip()}")
    
    def get_filtered_commits(self) -> List[str]:
        """Get all commit hashes, filtering out ignored commits."""
        # Get all commit hashes
        commit_hashes = self.run_git_command(['log', '--format=%H']).split('\n')
        if not commit_hashes or commit_hashes == ['']:
            return []
        
        filtered_commits = []
        for commit_hash in commit_hashes:
            # Get commit message
            commit_msg = self.run_git_command(['log', '--format=%s', '-1', commit_hash])
            
            # Skip commits with "ignoreme-python" in the message
            if 'ignoreme-python' in commit_msg.lower():
                continue
                
            filtered_commits.append(commit_hash)
        
        return list(reversed(filtered_commits))  # Oldest first
    
    def get_files_in_commit(self, commit_hash: str) -> List[str]:
        """Get list of files in a specific commit, excluding ignored files."""
        try:
            files = self.run_git_command(['ls-tree', '--name-only', '-r', commit_hash]).split('\n')
            # Filter out script files and history file
            filtered_files = []
            for file in files:
                if file and not (file.endswith(self.script_name) or file == self.history_file):
                    filtered_files.append(file)
            return filtered_files
        except RuntimeError:
            return []
    
    def get_poem_content_at_commit(self, commit_hash: str) -> Optional[str]:
        """Get the content of poem.txt at a specific commit."""
        # Try different possible paths for poem.txt
        possible_paths = [self.poem_file, f'Poem/{self.poem_file}']
        
        for path in possible_paths:
            try:
                content = self.run_git_command(['show', f'{commit_hash}:{path}'])
                return content
            except RuntimeError:
                continue
        
        return None
    
    def count_stanzas(self, content: str) -> int:
        """Count the number of stanzas in the poem content."""
        if not content.strip():
            return 0
        
        # Split by double newlines to separate stanzas
        stanzas = content.strip().split('\n\n')
        valid_stanzas = 0
        
        for stanza in stanzas:
            lines = [line.strip() for line in stanza.split('\n') if line.strip()]
            if len(lines) == 4:  # Each stanza must have exactly 4 lines
                valid_stanzas += 1
        
        return valid_stanzas
    
    def validate_test(self, test_num: int) -> bool:
        """Validate a specific test number (1-8)."""
        commits = self.get_filtered_commits()
        
        # Check if we have the expected number of commits
        if len(commits) != test_num:
            print(f"Test {test_num}: Expected {test_num} commits, found {len(commits)}")
            return False
        
        # Validate each commit
        for i, commit_hash in enumerate(commits):
            files = self.get_files_in_commit(commit_hash)
            
            # Each commit should only have poem.txt (allowing for directory prefix)
            expected_files = [self.poem_file, f'Poem/{self.poem_file}']
            if len(files) != 1 or files[0] not in expected_files:
                print(f"Test {test_num}: Commit {i+1} should only contain {self.poem_file}, found: {files}")
                return False
            
            # Get poem content at this commit
            poem_content = self.get_poem_content_at_commit(commit_hash)
            if poem_content is None:
                print(f"Test {test_num}: Could not read {self.poem_file} from commit {i+1}")
                return False
            
            # Check that the poem has the expected number of stanzas
            expected_stanzas = i + 1
            actual_stanzas = self.count_stanzas(poem_content)
            
            if actual_stanzas != expected_stanzas:
                print(f"Test {test_num}: Commit {i+1} should have {expected_stanzas} stanzas, found {actual_stanzas}")
                return False
        
        return True
    
    def run_all_tests(self) -> None:
        """Run all 8 tests progressively."""
        history = self.load_test_history()
        
        print("Git Repository Poem Validator")
        print("=" * 40)
        
        for test_num in range(1, 9):
            test_key = f"test_{test_num}"
            
            # Check if test was already passed
            if history.get(test_key, False):
                print(f"Test {test_num}: PASSED (previously)")
                continue
            
            # Run the test
            print(f"Running Test {test_num}...")
            
            if self.validate_test(test_num):
                print(f"Test {test_num}: PASSED")
                history[test_key] = True
                self.save_test_history(history)
            else:
                print(f"Test {test_num}: FAILED")
                # Don't run subsequent tests since they're progressive
                break
        
        # Summary
        passed_tests = sum(1 for i in range(1, 9) if history.get(f"test_{i}", False))
        print(f"\nSummary: {passed_tests}/8 tests passed")
        
        if passed_tests == 8:
            print("🎉 All tests passed! Repository validation complete.")
        else:
            print(f"Next: Work on Test {passed_tests + 1}")


def main():
    """Main entry point."""
    try:
        validator = GitRepoValidator()
        validator.run_all_tests()
    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()