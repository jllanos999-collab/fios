-- Punto de entrada del cliente de Distrito Neón.

local Controllers = script.Parent:WaitForChild("Controllers")

local order = { "Effects", "HUD", "Ambient", "Secret", "Boxing", "Weapons", "Gallery", "Roulette", "Magnate" }

for _, name in order do
	local ok, err = pcall(function()
		local module = require(Controllers:WaitForChild(name))
		if name == "Ambient" then
			task.spawn(module.Start) -- espera a que el mapa exista
		else
			module.Start()
		end
	end)
	if not ok then
		warn("[Distrito Neón] error iniciando " .. name .. ": " .. tostring(err))
	end
end
