-- Magnate (cliente): panel de partida, propiedades, dados, cartas y cámara cenital del tablero.

local Players = game:GetService("Players")
local RunService = game:GetService("RunService")
local TweenService = game:GetService("TweenService")

local Shared = game:GetService("ReplicatedStorage"):WaitForChild("Shared")
local Config = require(Shared.Config)
local Net = require(Shared.Net)
local BoardData = require(Shared.BoardData)
local Theme = require(script.Parent.Parent.UI.Theme)
local HUD = require(script.Parent.HUD)

local C = Theme.Colors
local GREEN = Color3.fromRGB(70, 200, 120)
local player = Players.LocalPlayer
local Magnate = {}

local actionEvent = Net.Event("MagnateAction")
local gui: ScreenGui? = nil
local ui: { [string]: any } = {}
local camCF: CFrame? = nil
local camOn = false
local camConn: RBXScriptConnection? = nil
local state = nil
local logLines = {}

local function act(name: string, arg: any?)
	actionEvent:FireServer(name, arg)
end

local function setCamera(on: boolean)
	camOn = on and camCF ~= nil
	local cam = workspace.CurrentCamera
	if camOn then
		cam.CameraType = Enum.CameraType.Scriptable
		if not camConn then
			camConn = RunService.RenderStepped:Connect(function()
				if camOn and camCF then
					cam.CFrame = cam.CFrame:Lerp(camCF, 0.1)
				end
			end)
		end
	else
		if camConn then
			camConn:Disconnect()
			camConn = nil
		end
		cam.CameraType = Enum.CameraType.Custom
	end
end

local function close()
	if gui then
		gui:Destroy()
		gui = nil
	end
	ui = {}
	setCamera(false)
	camCF = nil
	state = nil
end

local function ensureGui()
	if gui then
		return
	end
	local g = Theme.Screen("MagnateUI", 12)
	gui = g
	local panel = Theme.Panel(g, UDim2.new(0, 360, 1, -40), UDim2.new(1, -16, 0.5, 0), Vector2.new(1, 0.5))
	ui.Panel = panel
	Theme.Label(panel, "🎩 MAGNATE", UDim2.new(1, -24, 0, 36), UDim2.fromOffset(12, 8), { Font = Theme.FontHeavy, Color = GREEN, AlignX = Enum.TextXAlignment.Left, Max = 26 })
	Theme.Button(panel, "📷", UDim2.fromOffset(40, 34), UDim2.new(1, -100, 0, 10), C.Panel2, function()
		setCamera(not camOn)
	end)
	Theme.Button(panel, "✕", UDim2.fromOffset(40, 34), UDim2.new(1, -52, 0, 10), C.Bad, function()
		act("Leave")
	end)
	ui.Players = Theme.Frame(panel, UDim2.new(1, -24, 0, 200), UDim2.fromOffset(12, 52), C.Bg, 1)
	Theme.List(ui.Players, 6)
	ui.Status = Theme.Label(panel, "", UDim2.new(1, -24, 0, 50), UDim2.fromOffset(12, 258), { Font = Theme.Font, Max = 18 })
	ui.Actions = Theme.Frame(panel, UDim2.new(1, -24, 0, 150), UDim2.fromOffset(12, 312), C.Bg, 1)
	local grid = Instance.new("UIGridLayout")
	grid.CellSize = UDim2.new(0.5, -4, 0, 44)
	grid.CellPadding = UDim2.fromOffset(8, 8)
	grid.SortOrder = Enum.SortOrder.LayoutOrder
	grid.Parent = ui.Actions
	ui.Log = Theme.Label(panel, "", UDim2.new(1, -24, 1, -484), UDim2.fromOffset(12, 472), { Font = Theme.FontBody, Color = C.Muted, AlignX = Enum.TextXAlignment.Left, AlignY = Enum.TextYAlignment.Bottom, TextSize = 14 })
	ui.Log.ClipsDescendants = true
	-- dados grandes
	ui.Dice = Theme.Label(g, "", UDim2.fromOffset(300, 120), UDim2.new(0.4, -150, 0.38, 0), { Font = Theme.FontHeavy, Color = Color3.new(1, 1, 1), Stroke = true, Max = 100 })
	ui.Dice.TextTransparency = 1
end

local function addAction(text: string, color: Color3, onClick: () -> (), order: number)
	local b = Theme.Button(ui.Actions, text, UDim2.new(), nil, color, onClick)
	b.LayoutOrder = order
	return b
end

local function clearActions()
	for _, c in ui.Actions:GetChildren() do
		if c:IsA("GuiButton") then
			c:Destroy()
		end
	end
end

local function playerRow(order: number, color: Color3, name: string, info: string, highlight: boolean, faded: boolean)
	local row = Theme.Frame(ui.Players, UDim2.new(1, 0, 0, 44), nil, C.Panel2, if faded then 0.6 else 0)
	row.LayoutOrder = order
	Theme.Corner(row, 10)
	if highlight then
		Theme.Stroke(row, C.Gold, 2)
	end
	local dot = Theme.Frame(row, UDim2.fromOffset(18, 18), UDim2.fromOffset(10, 13), color)
	Theme.Corner(dot, 9)
	Theme.Label(row, name, UDim2.new(0.55, -36, 1, 0), UDim2.fromOffset(36, 0), { AlignX = Enum.TextXAlignment.Left, Max = 16 })
	Theme.Label(row, info, UDim2.new(0.45, -10, 1, 0), UDim2.new(0.55, 0, 0, 0), { AlignX = Enum.TextXAlignment.Right, Color = C.Gold, Max = 16 })
end

local function openProperties()
	local s = state
	if not s or not s.Players then
		return
	end
	local myIndex
	for i, p in s.Players do
		if p.Seat == s.MySeat then
			myIndex = i
		end
	end
	local _, content, closeModal = Theme.Modal("MagnateProps", "🏘  Mis propiedades", UDim2.fromOffset(560, 520), GREEN)
	local scroll = Instance.new("ScrollingFrame")
	scroll.Size = UDim2.fromScale(1, 1)
	scroll.BackgroundTransparency = 1
	scroll.ScrollBarThickness = 6
	scroll.AutomaticCanvasSize = Enum.AutomaticSize.Y
	scroll.CanvasSize = UDim2.new()
	scroll.Parent = content
	Theme.List(scroll, 6)
	local any = false
	for i = 0, BoardData.Count - 1 do
		local o = s.Owners[tostring(i)]
		if o and o.Owner == myIndex then
			any = true
			local space = BoardData.Spaces[i]
			local row = Theme.Frame(scroll, UDim2.new(1, -10, 0, 52), nil, C.Panel2)
			row.LayoutOrder = i
			Theme.Corner(row, 10)
			local band = Theme.Frame(row, UDim2.new(0, 8, 1, -12), UDim2.fromOffset(6, 6), if space.Group then BoardData.Groups[space.Group].Color else C.Muted)
			Theme.Corner(band, 4)
			local houses = if o.Houses >= 5 then "🏨 hotel" elseif o.Houses > 0 then string.rep("🏠", o.Houses) else ""
			Theme.Label(row, space.Name .. "  " .. houses .. (if o.Mortgaged then "  (hipotecada)" else ""), UDim2.new(0.6, -20, 1, 0), UDim2.fromOffset(22, 0), { AlignX = Enum.TextXAlignment.Left, Max = 16 })
			if o.Mortgaged then
				Theme.Button(row, "Deshipotecar $" .. math.floor((space.Price or 0) * 0.55), UDim2.new(0.38, 0, 0, 38), UDim2.new(0.6, 0, 0, 7), C.Accent2, function()
					act("Unmortgage", i)
					closeModal()
				end)
			elseif space.Kind == "Property" and o.Houses < 5 then
				Theme.Button(row, "Construir $" .. (space.HouseCost or 0), UDim2.new(0.38, 0, 0, 38), UDim2.new(0.6, 0, 0, 7), GREEN, function()
					act("Build", i)
				end)
			end
		end
	end
	if not any then
		Theme.Label(scroll, "Aún no tienes propiedades.", UDim2.new(1, 0, 0, 40), nil, { Font = Theme.FontBody, Color = C.Muted, Max = 18 })
	end
	Theme.Label(scroll, "Completa un color para construir. Casas parejas: no más de 1 de diferencia en el grupo.", UDim2.new(1, -10, 0, 40), nil, { Font = Theme.FontBody, Color = C.Muted, Max = 14 }).LayoutOrder = 999
end

local function render(s)
	ensureGui()
	state = s
	if s.Camera then
		local first = camCF == nil
		camCF = s.Camera
		if first then
			setCamera(true)
		end
	end
	for _, c in ui.Players:GetChildren() do
		if c:IsA("Frame") then
			c:Destroy()
		end
	end
	clearActions()
	if s.Kind == "Lobby" then
		for i, seat in s.Seats do
			playerRow(i, seat.Color, if seat.Taken then seat.Name else "Silla libre", if seat.Bot then "🤖" elseif seat.Taken then "listo" else "", i == s.MySeat, not seat.Taken)
		end
		local isHost = s.Host == s.MySeat
		local count = 0
		for _, seat in s.Seats do
			if seat.Taken then
				count += 1
			end
		end
		ui.Status.Text = if isHost then "Eres el anfitrión. Añade bots o espera a más jugadores." else "Esperando a que el anfitrión empiece..."
		if isHost then
			addAction("➕ Añadir bot", C.Panel2, function()
				act("AddBot")
			end, 1)
			addAction("➖ Quitar bot", C.Panel2, function()
				act("RemoveBot")
			end, 2)
			local start = addAction("▶ Empezar", GREEN, function()
				act("Start")
			end, 3)
			Theme.SetEnabled(start, count >= 2)
		end
		addAction("Levantarse", C.Bad, function()
			act("Leave")
		end, 4)
		ui.Log.Text = "Reglas rápidas:\n• Compra calles y estaciones de Metro.\n• Con un color completo, la renta se duplica y puedes construir.\n• Pasar por la Salida da $" .. Config.Magnate.SalaryOnStart .. ".\n• Gana el último que no quiebre."
		return
	end

	-- partida
	local myIndex
	for i, p in s.Players do
		if p.Seat == s.MySeat then
			myIndex = i
		end
		local info = if p.Bankrupt then "quiebra" else ("$" .. p.Money .. (if p.Jail > 0 then " 🔒" else ""))
		playerRow(i, p.Color, p.Name .. (if p.Bot then " 🤖" else ""), info, i == s.Turn, p.Bankrupt)
	end
	local cur = s.Players[s.Turn]
	local mine = s.Turn == myIndex
	local secs = math.max(0, math.floor(s.TurnEnds or 0))
	if s.Phase == "End" then
		ui.Status.Text = "Partida terminada"
	elseif mine then
		local here = BoardData.Spaces[cur.Pos]
		ui.Status.Text = "<font color='#ffce54'>Tu turno</font> · " .. secs .. "s\nEstás en " .. here.Name
	else
		ui.Status.Text = "Turno de " .. cur.Name .. "\n" .. BoardData.Spaces[cur.Pos].Name
	end
	if mine and s.Phase ~= "End" then
		if s.Phase == "Roll" then
			addAction("🎲 Tirar dados", GREEN, function()
				act("Roll")
			end, 1)
			if cur.Jail > 0 then
				addAction("Pagar fianza $" .. Config.Magnate.JailFine, C.Gold, function()
					act("PayJail")
				end, 2)
			end
		elseif s.Phase == "Buy" and s.Pending then
			addAction("Comprar $" .. s.Pending.Price, GREEN, function()
				act("Buy")
			end, 1)
			addAction("Pasar", C.Panel2, function()
				act("Pass")
			end, 2)
		elseif s.Phase == "Manage" then
			addAction("Terminar turno", C.Accent2, function()
				act("EndTurn")
			end, 1)
		end
		addAction("🏘 Propiedades", C.Panel2, openProperties, 5)
	else
		addAction("🏘 Propiedades", C.Panel2, openProperties, 5)
	end
	addAction("Abandonar", C.Bad, function()
		act("Leave")
	end, 9)
	logLines = s.Log or logLines
	local tail = {}
	for i = math.max(1, #logLines - 9), #logLines do
		table.insert(tail, logLines[i])
	end
	ui.Log.Text = table.concat(tail, "\n")
end

local function showDice(d)
	if not ui.Dice then
		return
	end
	local faces = { "⚀", "⚁", "⚂", "⚃", "⚄", "⚅" }
	ui.Dice.TextTransparency = 0
	ui.Dice.TextStrokeTransparency = 0.3
	Theme.PlaySound(Config.Sounds.Dice, 0.6)
	task.spawn(function()
		for _ = 1, 8 do
			ui.Dice.Text = faces[math.random(1, 6)] .. " " .. faces[math.random(1, 6)]
			task.wait(0.06)
		end
		if ui.Dice then
			ui.Dice.Text = faces[d.Dice[1]] .. " " .. faces[d.Dice[2]]
			task.wait(1.4)
			if ui.Dice then
				TweenService:Create(ui.Dice, TweenInfo.new(0.4), { TextTransparency = 1, TextStrokeTransparency = 1 }):Play()
			end
		end
	end)
end

local function showCard(d)
	local g = gui
	if not g then
		return
	end
	local card = Theme.Panel(g, UDim2.fromOffset(380, 200), UDim2.new(0.4, 0, 0.45, 0))
	Theme.Label(card, "❓ SUERTE", UDim2.new(1, -20, 0, 40), UDim2.fromOffset(10, 12), { Font = Theme.FontHeavy, Color = C.Gold, Max = 28 })
	Theme.Label(card, d.Name .. ": " .. d.Text, UDim2.new(1, -30, 1, -70), UDim2.fromOffset(15, 56), { Font = Theme.Font, Max = 20 })
	local s = Instance.new("UIScale")
	s.Scale = 0.3
	s.Parent = card
	TweenService:Create(s, TweenInfo.new(0.3, Enum.EasingStyle.Back), { Scale = 1 }):Play()
	task.delay(2.8, function()
		card:Destroy()
	end)
end

function Magnate.Start()
	Net.Event("MagnateState").OnClientEvent:Connect(function(d)
		if d.Kind == "Closed" then
			close()
		elseif d.Kind == "Lobby" or d.Kind == "Game" then
			render(d)
		elseif d.Kind == "Log" then
			table.insert(logLines, d.Text)
			if ui.Log and state and state.Kind == "Game" then
				local tail = {}
				for i = math.max(1, #logLines - 9), #logLines do
					table.insert(tail, logLines[i])
				end
				ui.Log.Text = table.concat(tail, "\n")
			end
		elseif d.Kind == "Dice" then
			showDice(d)
		elseif d.Kind == "Card" then
			showCard(d)
		elseif d.Kind == "End" then
			HUD.Toast("🏆 " .. d.Winner .. " gana la partida de Magnate", "Event")
		end
	end)
	-- refrescar el contador de turno
	task.spawn(function()
		while true do
			task.wait(1)
			if state and state.Kind == "Game" and state.TurnEnds then
				state.TurnEnds -= 1
				if ui.Status and state.Players then
					local cur = state.Players[state.Turn]
					if cur and cur.Seat == state.MySeat and state.Phase ~= "End" then
						ui.Status.Text = "<font color='#ffce54'>Tu turno</font> · " .. math.max(0, math.floor(state.TurnEnds)) .. "s\nEstás en " .. BoardData.Spaces[cur.Pos].Name
					end
				end
			end
		end
	end)
	player.CharacterAdded:Connect(close)
end

return Magnate
