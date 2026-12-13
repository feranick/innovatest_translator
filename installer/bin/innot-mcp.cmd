@echo off
rem innot-mcp - the MCP server (stdio; installed by innot-setup)
"%~dp0..\python\python.exe" -m innovatest_translator.mcp_server %*
