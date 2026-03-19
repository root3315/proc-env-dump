#!/usr/bin/env python3
"""
Unit tests for proc-env-dump.
"""

import os
import sys
import json
import tempfile
import unittest
from io import StringIO
from datetime import datetime
from pathlib import Path

import proc_env_dump


class TestGetEnvVars(unittest.TestCase):
    """Tests for get_env_vars function."""

    def test_returns_dict(self):
        result = proc_env_dump.get_env_vars()
        self.assertIsInstance(result, dict)

    def test_contains_actual_env_vars(self):
        result = proc_env_dump.get_env_vars()
        self.assertTrue(len(result) > 0)

    def test_keys_are_strings(self):
        result = proc_env_dump.get_env_vars()
        for key in result.keys():
            self.assertIsInstance(key, str)

    def test_values_are_strings(self):
        result = proc_env_dump.get_env_vars()
        for value in result.values():
            self.assertIsInstance(value, str)


class TestFilterEnvVars(unittest.TestCase):
    """Tests for filter_env_vars function."""

    def setUp(self):
        self.sample_env = {
            'PATH': '/usr/bin',
            'HOME': '/home/user',
            'USER': 'testuser',
            'DATABASE_URL': 'postgres://localhost',
            'API_KEY': 'secret123',
            'DEBUG': 'true',
        }

    def test_no_filters_returns_all(self):
        result = proc_env_dump.filter_env_vars(self.sample_env)
        self.assertEqual(len(result), len(self.sample_env))

    def test_include_pattern_filters_included(self):
        result = proc_env_dump.filter_env_vars(
            self.sample_env,
            include_patterns=['PATH', 'HOME']
        )
        self.assertEqual(set(result.keys()), {'PATH', 'HOME'})

    def test_include_pattern_case_insensitive(self):
        result = proc_env_dump.filter_env_vars(
            self.sample_env,
            include_patterns=['path']
        )
        self.assertEqual(set(result.keys()), {'PATH'})

    def test_exclude_pattern_filters_excluded(self):
        result = proc_env_dump.filter_env_vars(
            self.sample_env,
            exclude_patterns=['KEY', 'SECRET']
        )
        self.assertNotIn('API_KEY', result)
        self.assertIn('PATH', result)

    def test_exclude_pattern_case_insensitive(self):
        result = proc_env_dump.filter_env_vars(
            self.sample_env,
            exclude_patterns=['key']
        )
        self.assertNotIn('API_KEY', result)

    def test_include_and_exclude_combined(self):
        result = proc_env_dump.filter_env_vars(
            self.sample_env,
            include_patterns=['PATH', 'HOME', 'DATABASE_URL'],
            exclude_patterns=['DATABASE']
        )
        self.assertEqual(set(result.keys()), {'PATH', 'HOME'})

    def test_empty_result_when_no_match(self):
        result = proc_env_dump.filter_env_vars(
            self.sample_env,
            include_patterns=['NONEXISTENT']
        )
        self.assertEqual(len(result), 0)


class TestMaskSensitiveVars(unittest.TestCase):
    """Tests for mask_sensitive_vars function."""

    def setUp(self):
        self.sample_env = {
            'PATH': '/usr/bin',
            'HOME': '/home/user',
            'DB_PASSWORD': 'mypassword',
            'API_KEY': 'secret123',
            'AUTH_TOKEN': 'abc',
            'NORMAL_VAR': 'normalvalue',
        }

    def test_non_sensitive_unchanged(self):
        result = proc_env_dump.mask_sensitive_vars(self.sample_env)
        self.assertEqual(result['PATH'], self.sample_env['PATH'])
        self.assertEqual(result['HOME'], self.sample_env['HOME'])
        self.assertEqual(result['NORMAL_VAR'], self.sample_env['NORMAL_VAR'])

    def test_password_masked(self):
        result = proc_env_dump.mask_sensitive_vars(self.sample_env)
        masked = result['DB_PASSWORD']
        self.assertEqual(masked[:2], 'my')
        self.assertEqual(masked[-2:], 'rd')
        self.assertTrue(all(c == '*' for c in masked[2:-2]))

    def test_api_key_masked(self):
        result = proc_env_dump.mask_sensitive_vars(self.sample_env)
        masked = result['API_KEY']
        self.assertEqual(masked[:2], 'se')
        self.assertEqual(masked[-2:], '23')
        self.assertTrue(all(c == '*' for c in masked[2:-2]))

    def test_short_value_fully_masked(self):
        result = proc_env_dump.mask_sensitive_vars(self.sample_env)
        masked = result['AUTH_TOKEN']
        self.assertEqual(len(masked), len('abc'))
        self.assertTrue(all(c == '*' for c in masked))

    def test_custom_sensitive_keywords(self):
        custom_keywords = ['custom']
        env = {'CUSTOM_VAR': 'myvalue', 'NORMAL': 'test'}
        result = proc_env_dump.mask_sensitive_vars(env, sensitive_keywords=custom_keywords)
        self.assertNotEqual(result['CUSTOM_VAR'], 'myvalue')
        self.assertEqual(result['NORMAL'], 'test')


class TestFormatAsTable(unittest.TestCase):
    """Tests for format_as_table function."""

    def test_empty_dict_message(self):
        result = proc_env_dump.format_as_table({})
        self.assertIn('No environment variables', result)

    def test_contains_header_separator(self):
        env = {'VAR': 'value'}
        result = proc_env_dump.format_as_table(env)
        self.assertIn('+', result)

    def test_contains_variable_and_value(self):
        env = {'MY_VAR': 'my_value'}
        result = proc_env_dump.format_as_table(env)
        self.assertIn('MY_VAR', result)
        self.assertIn('my_value', result)

    def test_long_value_truncated(self):
        long_value = 'a' * 100
        env = {'VAR': long_value}
        result = proc_env_dump.format_as_table(env, max_value_length=20)
        self.assertIn('...', result)
        self.assertNotIn(long_value, result)

    def test_multiple_variables(self):
        env = {'VAR1': 'val1', 'VAR2': 'val2', 'VAR3': 'val3'}
        result = proc_env_dump.format_as_table(env)
        self.assertIn('VAR1', result)
        self.assertIn('VAR2', result)
        self.assertIn('VAR3', result)


class TestFormatAsJson(unittest.TestCase):
    """Tests for format_as_json function."""

    def test_valid_json(self):
        env = {'VAR': 'value', 'NUM': '123'}
        result = proc_env_dump.format_as_json(env)
        parsed = json.loads(result)
        self.assertEqual(parsed, env)

    def test_indented_output(self):
        env = {'VAR': 'value'}
        result = proc_env_dump.format_as_json(env)
        self.assertIn('\n', result)


class TestFormatAsExport(unittest.TestCase):
    """Tests for format_as_export function."""

    def test_export_format(self):
        env = {'VAR': 'value'}
        result = proc_env_dump.format_as_export(env)
        self.assertEqual(result, 'export VAR="value"')

    def test_special_chars_escaped(self):
        env = {'VAR': 'value$with"special\\chars'}
        result = proc_env_dump.format_as_export(env)
        self.assertIn('\\$', result)
        self.assertIn('\\"', result)
        self.assertIn('\\\\', result)

    def test_multiple_vars(self):
        env = {'VAR1': 'val1', 'VAR2': 'val2'}
        result = proc_env_dump.format_as_export(env)
        lines = result.split('\n')
        self.assertEqual(len(lines), 2)


class TestWriteToFile(unittest.TestCase):
    """Tests for write_to_file function."""

    def test_write_new_file(self):
        with tempfile.NamedTemporaryFile(mode='w', delete=False, suffix='.txt') as f:
            temp_path = f.name

        try:
            proc_env_dump.write_to_file('test content', temp_path)
            with open(temp_path, 'r') as f:
                content = f.read()
            self.assertEqual(content.strip(), 'test content')
        finally:
            os.unlink(temp_path)

    def test_write_appends(self):
        with tempfile.NamedTemporaryFile(mode='w', delete=False, suffix='.txt') as f:
            temp_path = f.name
            f.write('initial\n')

        try:
            proc_env_dump.write_to_file('appended', temp_path, append=True)
            with open(temp_path, 'r') as f:
                content = f.read()
            self.assertIn('initial', content)
            self.assertIn('appended', content)
        finally:
            os.unlink(temp_path)

    def test_newline_added_if_missing(self):
        with tempfile.NamedTemporaryFile(mode='w', delete=False, suffix='.txt') as f:
            temp_path = f.name

        try:
            proc_env_dump.write_to_file('no newline', temp_path)
            with open(temp_path, 'r') as f:
                content = f.read()
            self.assertTrue(content.endswith('\n'))
        finally:
            os.unlink(temp_path)


class TestGetProcessInfo(unittest.TestCase):
    """Tests for get_process_info function."""

    def test_returns_dict(self):
        result = proc_env_dump.get_process_info()
        self.assertIsInstance(result, dict)

    def test_contains_required_keys(self):
        result = proc_env_dump.get_process_info()
        self.assertIn('pid', result)
        self.assertIn('ppid', result)
        self.assertIn('cwd', result)
        self.assertIn('timestamp', result)

    def test_pid_is_positive_int(self):
        result = proc_env_dump.get_process_info()
        self.assertIsInstance(result['pid'], int)
        self.assertGreater(result['pid'], 0)

    def test_cwd_is_string(self):
        result = proc_env_dump.get_process_info()
        self.assertIsInstance(result['cwd'], str)

    def test_timestamp_is_valid_iso(self):
        result = proc_env_dump.get_process_info()
        timestamp = result['timestamp']
        parsed = datetime.fromisoformat(timestamp)
        self.assertIsInstance(parsed, datetime)


class TestBuildHeader(unittest.TestCase):
    """Tests for build_header function."""

    def test_contains_title(self):
        info = {'pid': 123, 'ppid': 1, 'cwd': '/tmp', 'timestamp': '2024-01-01'}
        result = proc_env_dump.build_header(info)
        self.assertIn('PROCESS ENVIRONMENT DUMP', result)

    def test_contains_process_info(self):
        info = {'pid': 123, 'ppid': 1, 'cwd': '/tmp', 'timestamp': '2024-01-01'}
        result = proc_env_dump.build_header(info)
        self.assertIn('123', result)
        self.assertIn('1', result)
        self.assertIn('/tmp', result)
        self.assertIn('2024-01-01', result)

    def test_contains_separator(self):
        info = {'pid': 123, 'ppid': 1, 'cwd': '/tmp', 'timestamp': '2024-01-01'}
        result = proc_env_dump.build_header(info)
        self.assertIn('=', result)


class TestCountByPrefix(unittest.TestCase):
    """Tests for count_by_prefix function."""

    def test_returns_list_of_tuples(self):
        env = {'PATH': '/bin', 'HOME': '/home', 'USER_NAME': 'test'}
        result = proc_env_dump.count_by_prefix(env)
        self.assertIsInstance(result, list)
        if result:
            self.assertIsInstance(result[0], tuple)
            self.assertEqual(len(result[0]), 2)

    def test_counts_correctly(self):
        env = {
            'PATH_A': '1',
            'PATH_B': '2',
            'HOME_VAR': '3',
        }
        result = proc_env_dump.count_by_prefix(env)
        prefix_dict = dict(result)
        self.assertEqual(prefix_dict.get('PATH', 0), 2)
        self.assertEqual(prefix_dict.get('HOME', 0), 1)

    def test_limits_to_15_results(self):
        env = {f'VAR_{i}': str(i) for i in range(100)}
        result = proc_env_dump.count_by_prefix(env)
        self.assertLessEqual(len(result), 15)


class TestPrintSummary(unittest.TestCase):
    """Tests for print_summary function."""

    def test_prints_without_error(self):
        env = {'VAR': 'value'}
        info = {'pid': 123, 'ppid': 1, 'cwd': '/tmp', 'timestamp': '2024-01-01'}
        captured = StringIO()
        old_stdout = sys.stdout
        sys.stdout = captured
        try:
            proc_env_dump.print_summary(env, info)
        finally:
            sys.stdout = old_stdout
        output = captured.getvalue()
        self.assertIn('Total variables', output)
        self.assertIn('123', output)


class TestMain(unittest.TestCase):
    """Tests for main function."""

    def test_help_flag(self):
        old_argv = sys.argv
        old_stdout = sys.stdout
        sys.argv = ['proc_env_dump', '--help']
        captured = StringIO()
        sys.stdout = captured
        try:
            with self.assertRaises(SystemExit):
                proc_env_dump.main()
        finally:
            sys.argv = old_argv
            sys.stdout = old_stdout
        output = captured.getvalue()
        self.assertIn('usage', output.lower())

    def test_basic_execution(self):
        old_argv = sys.argv
        old_stdout = sys.stdout
        sys.argv = ['proc_env_dump', '-q', '--no-header']
        captured = StringIO()
        sys.stdout = captured
        try:
            result = proc_env_dump.main()
        finally:
            sys.argv = old_argv
            sys.stdout = old_stdout
        self.assertEqual(result, 0)

    def test_json_format(self):
        old_argv = sys.argv
        old_stdout = sys.stdout
        sys.argv = ['proc_env_dump', '-f', 'json', '-q', '--no-header']
        captured = StringIO()
        sys.stdout = captured
        try:
            result = proc_env_dump.main()
        finally:
            sys.argv = old_argv
            sys.stdout = old_stdout
        output = captured.getvalue()
        parsed = json.loads(output)
        self.assertIsInstance(parsed, dict)

    def test_exclude_option(self):
        old_argv = sys.argv
        old_stdout = sys.stdout
        sys.argv = ['proc_env_dump', '-e', 'PATH', '-q', '--no-header', '-f', 'json']
        captured = StringIO()
        sys.stdout = captured
        try:
            result = proc_env_dump.main()
        finally:
            sys.argv = old_argv
            sys.stdout = old_stdout
        output = captured.getvalue()
        parsed = json.loads(output)
        for key in parsed.keys():
            self.assertNotIn('PATH', key.upper())

    def test_include_option(self):
        old_argv = sys.argv
        old_stdout = sys.stdout
        sys.argv = ['proc_env_dump', '-i', 'PATH', '-q', '--no-header', '-f', 'json']
        captured = StringIO()
        sys.stdout = captured
        try:
            result = proc_env_dump.main()
        finally:
            sys.argv = old_argv
            sys.stdout = old_stdout
        output = captured.getvalue()
        parsed = json.loads(output)
        for key in parsed.keys():
            self.assertIn('PATH', key.upper())

    def test_output_to_file(self):
        with tempfile.NamedTemporaryFile(mode='w', delete=False, suffix='.txt') as f:
            temp_path = f.name

        old_argv = sys.argv
        old_stdout = sys.stdout
        sys.argv = ['proc_env_dump', '-o', temp_path, '-q']
        captured = StringIO()
        sys.stdout = captured
        try:
            result = proc_env_dump.main()
        finally:
            sys.argv = old_argv
            sys.stdout = old_stdout

        try:
            self.assertEqual(result, 0)
            with open(temp_path, 'r') as f:
                content = f.read()
            self.assertIn('PROCESS ENVIRONMENT DUMP', content)
        finally:
            os.unlink(temp_path)

    def test_mask_option(self):
        os.environ['TEST_PASSWORD'] = 'secretvalue'
        old_argv = sys.argv
        old_stdout = sys.stdout
        sys.argv = ['proc_env_dump', '-m', '-i', 'TEST_PASSWORD', '-q', '--no-header', '-f', 'json']
        captured = StringIO()
        sys.stdout = captured
        try:
            result = proc_env_dump.main()
        finally:
            sys.argv = old_argv
            sys.stdout = old_stdout
            del os.environ['TEST_PASSWORD']
        output = captured.getvalue()
        parsed = json.loads(output)
        value = parsed.get('TEST_PASSWORD', '')
        self.assertIn('*', value)


if __name__ == '__main__':
    unittest.main()
