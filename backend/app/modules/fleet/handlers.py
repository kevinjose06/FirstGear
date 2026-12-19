"""Event handlers for the fleet module.

Fleet primarily publishes events (instructor.unavailable, vehicle.downtime,
vehicle.breakdown, fine.traced). Subscribing logic for replanning lives in
modules/scheduling/handlers.py.
"""
