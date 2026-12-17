-- Cerradura de la rejilla oxidada: teclado de 4 dígitos.

local TweenService = game:GetService("TweenService")

local Shared = game:GetService("ReplicatedStorage"):WaitForChild("Shared")
local Net = require(Shared.Net)
local Theme = require(script.Parent.Parent.UI.Theme)
local HUD = require(script.Parent.HUD)

local Secret = {}
local C = Theme.Colors

local display: TextLabel? = nil
local closeFn: (() -> ())? = nil
local entered = ""

local function refresh()
	if display then
		local shown = entered .. string.rep("·", 4 - #entered)
		display.Text = string.gsub(shown, ".", "%0 ")
	end
end

local function open()
	entered = ""
	local _, content, close = Theme.Modal("SecretLock", "🔩  Rejilla oxidada", UDim2.fromOffset(360, 520), C.Bad)
	closeFn = close
	Theme.Label(content, "Un candado con 4 ruedas. Alguien dejó marcas por el distrito: 1º, 2º, 3º, 4º...", UDim2.new(1, 0, 0, 44), nil, { Font = Theme.FontBody, Color = C.Muted, Max = 15 })
	local screen = Theme.Frame(content, UDim2.new(1, 0, 0, 64), UDim2.fromOffset(0, 52), Color3.fromRGB(10, 8, 10))
	Theme.Corner(screen, 10)
	Theme.Stroke(screen, C.Bad, 2, 0.3)
	display = Theme.Label(screen, "", UDim2.fromScale(1, 1), nil, { Font = Enum.Font.Code, Color = Color3.fromRGB(255, 90, 90), Max = 40 })
	refresh()
	local pad = Theme.Frame(content, UDim2.new(1, 0, 1, -130), UDim2.fromOffset(0, 128), C.Bg, 1)
	local grid = Instance.new("UIGridLayout")
	grid.CellSize = UDim2.new(1 / 3, -8, 0.25, -8)
	grid.CellPadding = UDim2.fromOffset(8, 8)
	grid.SortOrder = Enum.SortOrder.LayoutOrder
	grid.Parent = pad
	local keys = { "1", "2", "3", "4", "5", "6", "7", "8", "9", "⌫", "0", "✔" }
	for i, k in keys do
		local color = if k == "✔" then C.Good elseif k == "⌫" then C.Panel2 else Color3.fromRGB(60, 50, 56)
		local b = Theme.Button(pad, k, UDim2.new(), nil, color, function()
			if k == "⌫" then
				entered = string.sub(entered, 1, -2)
			elseif k == "✔" then
				if #entered == 4 then
					Net.Event("SecretCode"):FireServer(entered)
				end
			elseif #entered < 4 then
				entered ..= k
			end
			refresh()
		end)
		b.LayoutOrder = i
	end
end

function Secret.Start()
	Net.Event("SecretPrompt").OnClientEvent:Connect(open)
	Net.Event("SecretCode").OnClientEvent:Connect(function(ok)
		if ok then
			HUD.Toast("*clac* La rejilla se abre... bajas a la oscuridad.", "Event")
			if closeFn then
				closeFn()
			end
		else
			entered = ""
			refresh()
			HUD.Toast("El candado no cede.", "Error")
			if display then
				local base = display.Position
				for i = 1, 4 do
					TweenService:Create(display, TweenInfo.new(0.04), { Position = base + UDim2.fromOffset(if i % 2 == 0 then -8 else 8, 0) }):Play()
					task.wait(0.04)
				end
				display.Position = base
			end
		end
	end)
end

return Secret
