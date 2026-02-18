#!/bin/sh
# Called by librespot on playback events.
# PLAYER_EVENT is set by librespot (playing, paused, stopped, etc.)
echo "$PLAYER_EVENT" > /tmp/spotify-events
