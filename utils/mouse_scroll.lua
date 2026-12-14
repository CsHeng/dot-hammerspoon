local M = {}

function M.shouldReverse()
    return hs.mouse.scrollDirection() == "natural"
end

function M.start(log)
    local properties = hs.eventtap.event.properties
    local tap = hs.eventtap.new({ hs.eventtap.event.types.scrollWheel }, function(event)
        if
            event:getProperty(properties.scrollWheelEventIsContinuous) ~= 0 or not M.shouldReverse()
        then
            return false
        end

        local vertical = event:getProperty(properties.scrollWheelEventDeltaAxis1)
        if vertical == 0 then
            return false
        end

        event:setProperty(properties.scrollWheelEventDeltaAxis1, -vertical)
        log.d("Reversed mouse scroll direction")
        return true, { event }
    end)

    tap:start()
    log.i("Mouse wheel listener started")
    return tap
end

return M
