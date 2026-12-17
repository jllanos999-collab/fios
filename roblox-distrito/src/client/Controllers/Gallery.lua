-- Galería (cliente): editor de píxeles 32x32, propinas y visor de colección.

local UserInputService = game:GetService("UserInputService")

local Shared = game:GetService("ReplicatedStorage"):WaitForChild("Shared")
local Config = require(Shared.Config)
local Net = require(Shared.Net)
local Palette = require(Shared.Palette)
local Theme = require(script.Parent.Parent.UI.Theme)
local HUD = require(script.Parent.HUD)

local G = Config.Gallery
local N = G.CanvasSize
local C = Theme.Colors
local Gallery = {}

--------------------------------------------------------------------------------
-- Editor de pintura
--------------------------------------------------------------------------------

local function openEditor(data)
	local slots = data.Slots
	local gui, content, close = Theme.Modal("PaintEditor", "🎨  Tu caballete", UDim2.fromOffset(900, 640), Color3.fromRGB(196, 120, 255))

	local pixels = table.create(N * N, "0")
	local cells: { Frame } = {}
	local history: { string } = {}
	local colorIndex = 6 -- negro
	local tool = "Pincel"
	local brush = 1
	local slot = 1
	local painting = false

	local function encode(): string
		return table.concat(pixels)
	end
	local function load(str: string)
		for i = 1, N * N do
			local ch = string.sub(str, i, i)
			pixels[i] = ch
			cells[i].BackgroundColor3 = Palette.ColorOf(ch)
		end
	end
	local function pushHistory()
		table.insert(history, encode())
		if #history > 40 then
			table.remove(history, 1)
		end
	end

	-- lienzo
	local canvasHolder = Theme.Frame(content, UDim2.new(0, 520, 0, 520), UDim2.fromOffset(0, 4), Color3.fromRGB(10, 10, 14))
	Theme.Corner(canvasHolder, 8)
	Theme.Stroke(canvasHolder, Color3.fromRGB(120, 86, 40), 4)
	local canvas = Theme.Frame(canvasHolder, UDim2.new(1, -8, 1, -8), UDim2.fromOffset(4, 4), Color3.new(1, 1, 1))
	canvas.Active = true
	local grid = Instance.new("UIGridLayout")
	grid.CellSize = UDim2.fromScale(1 / N, 1 / N)
	grid.CellPadding = UDim2.fromOffset(0, 0)
	grid.SortOrder = Enum.SortOrder.LayoutOrder
	grid.Parent = canvas
	for i = 1, N * N do
		local f = Instance.new("Frame")
		f.BorderSizePixel = 0
		f.BackgroundColor3 = Palette.Colors[1]
		f.LayoutOrder = i
		f.Parent = canvas
		cells[i] = f
	end
	local gridOverlay = Instance.new("UIStroke")
	gridOverlay.Transparency = 1
	gridOverlay.Parent = canvas

	local function setPixel(x: number, y: number, ch: string)
		if x < 0 or y < 0 or x >= N or y >= N then
			return
		end
		local i = y * N + x + 1
		if pixels[i] ~= ch then
			pixels[i] = ch
			cells[i].BackgroundColor3 = Palette.ColorOf(ch)
		end
	end

	local function fill(x: number, y: number, ch: string)
		local target = pixels[y * N + x + 1]
		if target == ch then
			return
		end
		local stack = { { x, y } }
		while #stack > 0 do
			local p = table.remove(stack)
			local px, py = p[1], p[2]
			if px >= 0 and py >= 0 and px < N and py < N and pixels[py * N + px + 1] == target then
				setPixel(px, py, ch)
				table.insert(stack, { px + 1, py })
				table.insert(stack, { px - 1, py })
				table.insert(stack, { px, py + 1 })
				table.insert(stack, { px, py - 1 })
			end
		end
	end

	local swatchSelected: Frame? = nil
	local currentSwatch: Frame
	local function selectColor(i: number)
		colorIndex = i
		currentSwatch.BackgroundColor3 = Palette.Colors[i]
		if swatchSelected then
			local s = swatchSelected:FindFirstChildOfClass("UIStroke")
			if s then
				s.Color = Color3.new(0, 0, 0)
				s.Thickness = 1
			end
		end
	end

	local function cellAt(pos: Vector2): (number?, number?)
		local abs = canvas.AbsolutePosition
		local size = canvas.AbsoluteSize
		local rx = (pos.X - abs.X) / size.X
		local ry = (pos.Y - abs.Y) / size.Y
		if rx < 0 or ry < 0 or rx >= 1 or ry >= 1 then
			return nil, nil
		end
		return math.floor(rx * N), math.floor(ry * N)
	end

	local lastX, lastY = nil, nil
	local function applyAt(pos: Vector2)
		local x, y = cellAt(pos)
		if not x or not y then
			return
		end
		if tool == "Gotero" then
			selectColor(Palette.IndexOf(pixels[y * N + x + 1]))
			tool = "Pincel"
			return
		end
		if tool == "Cubo" then
			fill(x, y, Palette.CharFor(colorIndex))
			return
		end
		local ch = if tool == "Borrador" then "0" else Palette.CharFor(colorIndex)
		-- interpolar entre el último punto para trazos continuos
		local points = { { x, y } }
		if lastX and lastY then
			local steps = math.max(math.abs(x - lastX), math.abs(y - lastY))
			for s = 1, steps do
				local t = s / steps
				table.insert(points, { math.floor(lastX + (x - lastX) * t + 0.5), math.floor(lastY + (y - lastY) * t + 0.5) })
			end
		end
		lastX, lastY = x, y
		local r = brush - 1
		for _, p in points do
			for dx = -r, r do
				for dy = -r, r do
					if dx * dx + dy * dy <= r * r + r then
						setPixel(p[1] + dx, p[2] + dy, ch)
					end
				end
			end
		end
	end

	canvas.InputBegan:Connect(function(input)
		if input.UserInputType == Enum.UserInputType.MouseButton1 or input.UserInputType == Enum.UserInputType.Touch then
			pushHistory()
			painting = true
			lastX, lastY = nil, nil
			applyAt(Vector2.new(input.Position.X, input.Position.Y))
		end
	end)
	local moveConn = UserInputService.InputChanged:Connect(function(input)
		if painting and (input.UserInputType == Enum.UserInputType.MouseMovement or input.UserInputType == Enum.UserInputType.Touch) then
			if tool == "Pincel" or tool == "Borrador" then
				applyAt(Vector2.new(input.Position.X, input.Position.Y))
			end
		end
	end)
	local endConn = UserInputService.InputEnded:Connect(function(input)
		if input.UserInputType == Enum.UserInputType.MouseButton1 or input.UserInputType == Enum.UserInputType.Touch then
			painting = false
			lastX, lastY = nil, nil
		end
	end)
	gui.Destroying:Connect(function()
		moveConn:Disconnect()
		endConn:Disconnect()
	end)

	-- panel derecho
	local side = Theme.Frame(content, UDim2.new(1, -540, 1, 0), UDim2.fromOffset(540, 0), C.Bg, 1)
	Theme.Label(side, "Paleta", UDim2.new(1, 0, 0, 20), nil, { AlignX = Enum.TextXAlignment.Left, Max = 16, Color = C.Muted })
	local pal = Theme.Frame(side, UDim2.new(1, 0, 0, 160), UDim2.fromOffset(0, 24), C.Bg, 1)
	local pg = Instance.new("UIGridLayout")
	pg.CellSize = UDim2.fromOffset(36, 36)
	pg.CellPadding = UDim2.fromOffset(6, 4)
	pg.SortOrder = Enum.SortOrder.LayoutOrder
	pg.Parent = pal
	for i, color in Palette.Colors do
		local sw = Instance.new("TextButton")
		sw.Text = ""
		sw.AutoButtonColor = false
		sw.BackgroundColor3 = color
		sw.LayoutOrder = i
		sw.Parent = pal
		Theme.Corner(sw, 8)
		Theme.Stroke(sw, Color3.new(0, 0, 0), 1, 0.3)
		sw.Activated:Connect(function()
			if tool == "Borrador" or tool == "Gotero" then
				tool = "Pincel"
			end
			selectColor(i)
		end)
	end
	currentSwatch = Theme.Frame(side, UDim2.fromOffset(60, 60), UDim2.fromOffset(0, 192), Palette.Colors[colorIndex])
	Theme.Corner(currentSwatch, 12)
	Theme.Stroke(currentSwatch, Color3.new(1, 1, 1), 2, 0.2)
	local toolLabel = Theme.Label(side, "Herramienta: Pincel", UDim2.new(1, -70, 0, 26), UDim2.fromOffset(70, 192), { AlignX = Enum.TextXAlignment.Left, Max = 16 })
	local brushLabel = Theme.Label(side, "Tamaño: 1", UDim2.new(1, -70, 0, 26), UDim2.fromOffset(70, 222), { AlignX = Enum.TextXAlignment.Left, Max = 16, Color = C.Muted })

	local tools = Theme.Frame(side, UDim2.new(1, 0, 0, 40), UDim2.fromOffset(0, 262), C.Bg, 1)
	Theme.List(tools, 6, true)
	local function refreshTool()
		toolLabel.Text = "Herramienta: " .. tool
		brushLabel.Text = "Tamaño: " .. brush
	end
	for i, t in { { "🖌", "Pincel" }, { "🧽", "Borrador" }, { "🪣", "Cubo" }, { "💧", "Gotero" } } do
		local b = Theme.Button(tools, t[1], UDim2.fromOffset(52, 40), nil, C.Panel2, function()
			tool = t[2]
			refreshTool()
		end)
		b.LayoutOrder = i
	end
	local sizeB = Theme.Button(tools, "⬤", UDim2.fromOffset(52, 40), nil, C.Panel2, function()
		brush = brush % 3 + 1
		refreshTool()
	end)
	sizeB.LayoutOrder = 5
	local undo = Theme.Button(tools, "↶", UDim2.fromOffset(52, 40), nil, C.Panel2, function()
		local prev = table.remove(history)
		if prev then
			load(prev)
		end
	end)
	undo.LayoutOrder = 6

	-- huecos (3 marcos del puesto)
	Theme.Label(side, "Marco del puesto", UDim2.new(1, 0, 0, 20), UDim2.fromOffset(0, 312), { AlignX = Enum.TextXAlignment.Left, Max = 16, Color = C.Muted })
	local slotRow = Theme.Frame(side, UDim2.new(1, 0, 0, 40), UDim2.fromOffset(0, 336), C.Bg, 1)
	Theme.List(slotRow, 6, true)
	local titleBox: TextBox
	local priceBox: TextBox
	local slotButtons = {}
	local function selectSlot(i: number)
		slot = i
		for j, b in slotButtons do
			b.BackgroundColor3 = if j == i then Color3.fromRGB(196, 120, 255) else C.Panel2
		end
		local s = slots[i]
		if s then
			load(s.Data)
			titleBox.Text = s.Title
			priceBox.Text = tostring(s.Price)
		end
	end
	for i = 1, G.SlotsPerBooth do
		local b = Theme.Button(slotRow, (if slots[i] then "🖼 " else "▢ ") .. i, UDim2.fromOffset(78, 40), nil, C.Panel2, function()
			selectSlot(i)
		end)
		b.LayoutOrder = i
		slotButtons[i] = b
	end
	local clearB = Theme.Button(slotRow, "Limpiar", UDim2.fromOffset(84, 40), nil, C.Bad, function()
		pushHistory()
		load(Palette.Blank(N))
	end)
	clearB.LayoutOrder = 9

	local function textBox(placeholder: string, y: number): TextBox
		local tb = Instance.new("TextBox")
		tb.Size = UDim2.new(1, 0, 0, 40)
		tb.Position = UDim2.fromOffset(0, y)
		tb.BackgroundColor3 = C.Panel2
		tb.PlaceholderText = placeholder
		tb.PlaceholderColor3 = C.Muted
		tb.Text = ""
		tb.TextColor3 = C.Text
		tb.Font = Theme.Font
		tb.TextSize = 18
		tb.ClearTextOnFocus = false
		tb.Parent = side
		Theme.Corner(tb, 8)
		Theme.Padding(tb, 8)
		return tb
	end
	titleBox = textBox("Título de la obra", 388)
	priceBox = textBox("Precio en " .. Config.Currency .. " (0 = no se vende)", 436)
	priceBox:GetPropertyChangedSignal("Text"):Connect(function()
		local digits = string.gsub(priceBox.Text, "%D", "")
		if digits ~= priceBox.Text then
			priceBox.Text = digits
		end
	end)

	Theme.Button(side, "Exponer obra", UDim2.new(0.62, -4, 0, 48), UDim2.fromOffset(0, 488), C.Good, function()
		local price = tonumber(priceBox.Text) or 0
		Net.Event("GallerySubmit"):FireServer(slot, titleBox.Text, price, encode())
		close()
	end)
	Theme.Button(side, "Quitar", UDim2.new(0.38, -4, 0, 48), UDim2.new(0.62, 4, 0, 488), C.Panel2, function()
		Net.Event("GalleryAction"):FireServer("Remove", slot)
		close()
	end)
	Theme.Button(side, "Dejar mi puesto", UDim2.new(1, 0, 0, 30), UDim2.fromOffset(0, 544), C.Bad, function()
		Net.Event("GalleryAction"):FireServer("Release")
		close()
	end)

	selectColor(colorIndex)
	refreshTool()
	-- abrir en el primer hueco vacío (o el 1)
	local firstEmpty = 1
	for i = 1, G.SlotsPerBooth do
		if not slots[i] then
			firstEmpty = i
			break
		end
	end
	selectSlot(firstEmpty)
end

--------------------------------------------------------------------------------
-- Propinas y colección
--------------------------------------------------------------------------------

local function openTip(d)
	local _, content, close = Theme.Modal("TipMenu", "💝  Propina para " .. d.Artist, UDim2.fromOffset(440, 220), C.Gold)
	local row = Theme.Frame(content, UDim2.new(1, 0, 0, 70), UDim2.fromOffset(0, 20), C.Bg, 1)
	Theme.List(row, 12, true, Enum.HorizontalAlignment.Center)
	for i, amount in d.Amounts do
		local b = Theme.Button(row, amount .. " 🪙", UDim2.fromOffset(120, 64), nil, C.Gold, function()
			Net.Event("GalleryAction"):FireServer("Tip", d.Booth, amount)
			close()
		end)
		b.TextColor3 = Color3.fromRGB(40, 30, 10)
		b.LayoutOrder = i
	end
end

local function openCollection(list)
	local _, content, _ = Theme.Modal("ArtCollection", "🖼  Mi colección (" .. #list .. "/" .. G.MaxCollection .. ")", UDim2.fromOffset(760, 560), Color3.fromRGB(196, 120, 255))
	if #list == 0 then
		Theme.Label(content, "Todavía no compraste obras. ¡Recorre los puestos de la galería!", UDim2.fromScale(1, 0.3), UDim2.fromScale(0, 0.3), { Font = Theme.FontBody, Color = C.Muted, Max = 20 })
		return
	end
	local scroll = Instance.new("ScrollingFrame")
	scroll.Size = UDim2.fromScale(1, 1)
	scroll.BackgroundTransparency = 1
	scroll.ScrollBarThickness = 6
	scroll.AutomaticCanvasSize = Enum.AutomaticSize.Y
	scroll.CanvasSize = UDim2.new()
	scroll.Parent = content
	local grid = Instance.new("UIGridLayout")
	grid.CellSize = UDim2.fromOffset(160, 200)
	grid.CellPadding = UDim2.fromOffset(14, 14)
	grid.Parent = scroll
	for _, art in list do
		local card = Theme.Frame(scroll, UDim2.new(), nil, C.Panel2)
		Theme.Corner(card, 10)
		local frame = Theme.Frame(card, UDim2.fromOffset(144, 144), UDim2.fromOffset(8, 8), Color3.fromRGB(120, 86, 40))
		local pic = Theme.Frame(frame, UDim2.new(1, -8, 1, -8), UDim2.fromOffset(4, 4), Color3.new(1, 1, 1))
		if Palette.IsValid(art.Data, N) then
			Palette.Render(pic, art.Data, N)
		end
		Theme.Label(card, "«" .. art.Title .. "»", UDim2.new(1, -10, 0, 20), UDim2.fromOffset(5, 154), { Max = 14 })
		Theme.Label(card, "de " .. art.Artist, UDim2.new(1, -10, 0, 18), UDim2.fromOffset(5, 174), { Font = Theme.FontBody, Color = C.Muted, Max = 13 })
	end
end

function Gallery.Start()
	Net.Event("GalleryOpenPaint").OnClientEvent:Connect(openEditor)
	Net.Event("GalleryCollection").OnClientEvent:Connect(openCollection)
	Net.Event("GalleryAction").OnClientEvent:Connect(function(d)
		if d.Kind == "TipMenu" then
			openTip(d)
		end
	end)
	local _ = HUD
end

return Gallery
