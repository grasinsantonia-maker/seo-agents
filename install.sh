#!/bin/bash
# SEO/GEO Agents Installer for Claude Code
# =========================================

set -e

echo "=========================================="
echo "  SEO/GEO Agents Installer"
echo "=========================================="

# Detect home directory
HOME_DIR="$HOME"
INSTALL_DIR="$HOME_DIR/seo-agents"
CLAUDE_AGENTS_DIR="$HOME_DIR/.claude/agents"

echo ""
echo "Installation paths:"
echo "  Python agents: $INSTALL_DIR"
echo "  Claude skills: $CLAUDE_AGENTS_DIR"
echo ""

# Create directories
mkdir -p "$INSTALL_DIR"
mkdir -p "$CLAUDE_AGENTS_DIR"

# Copy Python agents
echo "Installing Python agents..."
cp -r python_agents/* "$INSTALL_DIR/"

# Update paths in base_agent.py for the new user
echo "Configuring paths..."
sed -i.bak "s|/Users/antoniasepulvedagrasins|$HOME_DIR|g" "$INSTALL_DIR/base_agent.py"
sed -i.bak "s|/Users/antoniasepulvedagrasins|$HOME_DIR|g" "$INSTALL_DIR/data_agent.py"
sed -i.bak "s|/Users/antoniasepulvedagrasins|$HOME_DIR|g" "$INSTALL_DIR/validation_agent.py"
sed -i.bak "s|/Users/antoniasepulvedagrasins|$HOME_DIR|g" "$INSTALL_DIR/analysis_agent.py"
sed -i.bak "s|/Users/antoniasepulvedagrasins|$HOME_DIR|g" "$INSTALL_DIR/geo_agent.py"

# Clean up backup files
rm -f "$INSTALL_DIR"/*.bak

# Copy and update Claude skill wrappers
echo "Installing Claude Code skill wrappers..."
for skill in claude_skills/*.md; do
    filename=$(basename "$skill")
    sed "s|/Users/antoniasepulvedagrasins|$HOME_DIR|g" "$skill" > "$CLAUDE_AGENTS_DIR/$filename"
done

# Make Python files executable
chmod +x "$INSTALL_DIR"/*.py

# Install Python dependencies
echo ""
echo "Installing Python dependencies..."
pip3 install google-api-python-client google-analytics-data requests beautifulsoup4 --quiet

echo ""
echo "=========================================="
echo "  Installation Complete!"
echo "=========================================="
echo ""
echo "Python agents installed to: $INSTALL_DIR"
echo "Claude skills installed to: $CLAUDE_AGENTS_DIR"
echo ""
echo "NEXT STEPS:"
echo "1. Configure your API credentials in: $INSTALL_DIR/base_agent.py"
echo "   - GSC_CREDENTIALS_PATH: Path to your Google service account JSON"
echo "   - SE_RANKING_DATA_API_KEY: Your SE Ranking Data API key"
echo "   - SE_RANKING_PROJECT_API_KEY: Your SE Ranking Project API key"
echo ""
echo "2. Add your clients to PROPERTY_MAP in base_agent.py"
echo ""
echo "3. Test the installation:"
echo "   python3 $INSTALL_DIR/base_agent.py --list"
echo ""
echo "4. Use in Claude Code conversations:"
echo "   - 'Fetch data for [client]' -> Data Agent"
echo "   - 'Validate [client] data' -> Validation Agent"
echo "   - 'Find opportunities for [client]' -> Analysis Agent"
echo "   - 'Check AI presence for [client]' -> GEO Agent"
echo ""
