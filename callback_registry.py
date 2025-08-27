"""
Callback Registry Module

This module ensures all dashboard callbacks are registered during app initialization,
before the app starts running. This fixes the timing issue where callbacks were
registered too late during layout rendering.
"""

def register_all_dashboard_callbacks(app):
    """
    Register all dashboard callbacks during app initialization.
    This must be called before app.run() to ensure callbacks are active.
    
    Args:
        app: The Dash app instance to register callbacks with
    """
    print("Registering all dashboard callbacks...")
    
    # Import dashboard modules
    from dashboard import spx_flow, options_structure, odte
    
    # Register SPX Flow callbacks
    print("  - Registering SPX Flow callbacks...")
    spx_flow.register_callbacks(app, "spx:ctrl", "spx:price", "spx:gex", "spx:dex", "spx:bbp")
    
    # Register Options Structure callbacks
    print("  - Registering Options Structure callbacks...")
    options_structure.register_callbacks(app, "opt:ctrl", "opt:wings", "opt:rr25", "opt:skewc", "opt:skewnorm")
    
    # Register 0DTE callbacks
    print("  - Registering 0DTE callbacks...")
    odte.register_callbacks(app, "odte:global", "odte:bystrike", "odte:timeline", "odte:osc", "odte:polr")
    
    print("All dashboard callbacks registered successfully!")
