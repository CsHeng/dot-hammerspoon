-- Run with lua tests/mouse_scroll_spec.lua from the config root.
local direction = "natural"
local onWheel
local properties = {
    scrollWheelEventIsContinuous = "continuous",
    scrollWheelEventDeltaAxis1 = "vertical",
}

local function noop() end

local hs = {
    mouse = {
        scrollDirection = function()
            return direction
        end,
    },
    eventtap = {
        event = { properties = properties, types = { scrollWheel = 22 } },
        new = function(_, callback)
            onWheel = callback
            return { start = noop }
        end,
    },
}

local loadScroll, err = loadfile("utils/mouse_scroll.lua", "t", { hs = hs })
local scroll = assert(loadScroll, err)()
scroll.start({ i = noop, d = noop })

local function check(continuous, vertical, expected)
    local event = {
        getProperty = rawget,
        setProperty = rawset,
        continuous = continuous,
        vertical = vertical,
        horizontal = 2,
    }
    local replaced, events = onWheel(event)
    assert(event.vertical == expected, "unexpected vertical direction for " .. direction)
    assert(event.horizontal == 2, "horizontal scrolling changed")
    if vertical == expected then
        assert(not replaced and events == nil, "unchanged event was intercepted")
    else
        assert(replaced and events[1] == event, "reversed event was not returned")
    end
end

check(0, 1, -1)
check(0, -1, 1)
check(1, 1, 1)
check(0, 0, 0)

-- The same listener must follow changes to Natural Scrolling without a reload.
direction = "normal"
check(0, 1, 1)
check(0, -1, -1)
check(1, -1, -1)
direction = "natural"
check(0, 1, -1)
print("Mouse scroll direction checks passed")
