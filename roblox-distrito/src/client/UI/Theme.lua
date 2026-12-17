--!strict
-- Sistema visual de la interfaz: colores, tipografías y componentes reutilizables.

local TweenService = game:GetService("TweenService")
local SoundService = game:GetService("SoundService")
local Players = game:GetService("Players")

local Shared = game:GetService("ReplicatedStorage"):WaitForChild("Shared")
local Config = require(Shared.Config)

local Theme = {}

Theme.Colors = {
	Bg = Color3.fromRGB(16, 14, 24),
	Panel = Color3.fromRGB(26, 23, 38),
	Panel2 = Color3.fromRGB(36, 32, 52),
	Stroke = Color3.fromRGB(70, 62, 100),
	Text = Color3.fromRGB(240, 236, 250),
	Muted = Color3.fromRGB(160, 152, 186),
	Accent = Color3.fromRGB(255, 72, 160),
	Accent2 = Color3.fromRGB(84, 196, 255),
	Gold = Color3.fromRGB(255, 206, 84),
	Good = Color3.fromRGB(90, 220, 140),
	Bad = Color3.fromRGB(255, 80, 90),
}

Theme.Font = Enum.Font.GothamBold
Theme.FontHeavy = Enum.Font.GothamBlack
Theme.FontBody = Enum.Font.GothamMedium

local playerGui = (Players.LocalPlayer :: Player):WaitForChild("PlayerGui") :: PlayerGui

function Theme.Screen(name: string, order: number?): ScreenGui
	local existing = playerGui:FindFirstChild(name)
	if existing then
		existing:Destroy()
	end
	local g = Instance.new("ScreenGui")
	g.Name = name
	g.ResetOnSpawn = false
	g.IgnoreGuiInset = true
	g.ZIndexBehavior = Enum.ZIndexBehavior.Sibling
	g.DisplayOrder = order or 0
	g.Parent = playerGui
	return g
end

function Theme.Corner(parent: Instance, radius: number?): UICorner
	local c = Instance.new("UICorner")
	c.CornerRadius = UDim.new(0, radius or 12)
	c.Parent = parent
	return c
end

function Theme.Stroke(parent: Instance, color: Color3?, thickness: number?, transparency: number?): UIStroke
	local s = Instance.new("UIStroke")
	s.Color = color or Theme.Colors.Stroke
	s.Thickness = thickness or 1.5
	s.Transparency = transparency or 0
	s.ApplyStrokeMode = Enum.ApplyStrokeMode.Border
	s.Parent = parent
	return s
end

function Theme.Padding(parent: Instance, px: number)
	local p = Instance.new("UIPadding")
	p.PaddingTop = UDim.new(0, px)
	p.PaddingBottom = UDim.new(0, px)
	p.PaddingLeft = UDim.new(0, px)
	p.PaddingRight = UDim.new(0, px)
	p.Parent = parent
end

function Theme.List(parent: Instance, padding: number?, horizontal: boolean?, align: Enum.HorizontalAlignment?): UIListLayout
	local l = Instance.new("UIListLayout")
	l.Padding = UDim.new(0, padding or 8)
	l.FillDirection = if horizontal then Enum.FillDirection.Horizontal else Enum.FillDirection.Vertical
	l.SortOrder = Enum.SortOrder.LayoutOrder
	l.HorizontalAlignment = align or Enum.HorizontalAlignment.Left
	if horizontal then
		l.VerticalAlignment = Enum.VerticalAlignment.Center
	end
	l.Parent = parent
	return l
end

function Theme.Frame(parent: Instance, size: UDim2, pos: UDim2?, color: Color3?, transparency: number?): Frame
	local f = Instance.new("Frame")
	f.Size = size
	f.Position = pos or UDim2.new()
	f.BackgroundColor3 = color or Theme.Colors.Panel
	f.BackgroundTransparency = transparency or 0
	f.BorderSizePixel = 0
	f.Parent = parent
	return f
end

function Theme.Panel(parent: Instance, size: UDim2, pos: UDim2?, anchor: Vector2?): Frame
	local f = Theme.Frame(parent, size, pos, Theme.Colors.Panel, 0.05)
	f.AnchorPoint = anchor or Vector2.new(0.5, 0.5)
	Theme.Corner(f, 16)
	Theme.Stroke(f, Theme.Colors.Stroke, 2)
	local grad = Instance.new("UIGradient")
	grad.Color = ColorSequence.new(Color3.fromRGB(255, 255, 255), Color3.fromRGB(200, 196, 220))
	grad.Rotation = 90
	grad.Parent = f
	return f
end

function Theme.Label(parent: Instance, text: string, size: UDim2, pos: UDim2?, opts: { [string]: any }?): TextLabel
	local o: { [string]: any } = opts or {}
	local l = Instance.new("TextLabel")
	l.BackgroundTransparency = 1
	l.Size = size
	l.Position = pos or UDim2.new()
	l.Text = text
	l.Font = o.Font or Theme.Font
	l.TextColor3 = o.Color or Theme.Colors.Text
	l.TextXAlignment = o.AlignX or Enum.TextXAlignment.Center
	l.TextYAlignment = o.AlignY or Enum.TextYAlignment.Center
	l.TextWrapped = true
	l.RichText = true
	if o.TextSize then
		l.TextSize = o.TextSize
	else
		l.TextScaled = true
		local c = Instance.new("UITextSizeConstraint")
		c.MaxTextSize = o.Max or 28
		c.Parent = l
	end
	if o.Stroke then
		l.TextStrokeTransparency = 0.4
	end
	l.Parent = parent
	return l
end

local clickSound: Sound? = nil
function Theme.PlaySound(id: string?, volume: number?, pitch: number?)
	if not id or id == "" then
		return
	end
	local s = Instance.new("Sound")
	s.SoundId = id
	s.Volume = volume or 0.6
	s.PlaybackSpeed = pitch or 1
	s.Parent = SoundService
	s:Play()
	s.Ended:Once(function()
		s:Destroy()
	end)
	task.delay(8, function()
		if s.Parent then
			s:Destroy()
		end
	end)
end

function Theme.Click()
	if not clickSound then
		Theme.PlaySound(Config.Sounds.UIClick, 0.4)
	end
end

function Theme.Button(parent: Instance, text: string, size: UDim2, pos: UDim2?, color: Color3?, onClick: (() -> ())?): TextButton
	local base = color or Theme.Colors.Accent
	local b = Instance.new("TextButton")
	b.AutoButtonColor = false
	b.Size = size
	b.Position = pos or UDim2.new()
	b.BackgroundColor3 = base
	b.Text = text
	b.Font = Theme.Font
	b.TextColor3 = Color3.new(1, 1, 1)
	b.TextScaled = true
	b.RichText = true
	b.BorderSizePixel = 0
	local c = Instance.new("UITextSizeConstraint")
	c.MaxTextSize = 22
	c.Parent = b
	Theme.Corner(b, 10)
	Theme.Padding(b, 6)
	local stroke = Theme.Stroke(b, base:Lerp(Color3.new(1, 1, 1), 0.35), 1.5, 0.3)
	local grad = Instance.new("UIGradient")
	grad.Color = ColorSequence.new(Color3.new(1, 1, 1), Color3.fromRGB(190, 190, 200))
	grad.Rotation = 90
	grad.Parent = b
	local scale = Instance.new("UIScale")
	scale.Parent = b
	local ti = TweenInfo.new(0.12, Enum.EasingStyle.Quad)
	b.MouseEnter:Connect(function()
		TweenService:Create(scale, ti, { Scale = 1.05 }):Play()
		TweenService:Create(stroke, ti, { Transparency = 0 }):Play()
	end)
	b.MouseLeave:Connect(function()
		TweenService:Create(scale, ti, { Scale = 1 }):Play()
		TweenService:Create(stroke, ti, { Transparency = 0.3 }):Play()
	end)
	b.MouseButton1Down:Connect(function()
		TweenService:Create(scale, ti, { Scale = 0.95 }):Play()
	end)
	b.MouseButton1Up:Connect(function()
		TweenService:Create(scale, ti, { Scale = 1.05 }):Play()
	end)
	if onClick then
		b.Activated:Connect(function()
			Theme.Click()
			onClick()
		end)
	end
	b.Parent = parent
	return b
end

function Theme.SetEnabled(b: TextButton, on: boolean)
	b.Active = on
	b.AutoButtonColor = false
	b.BackgroundTransparency = if on then 0 else 0.55
	b.TextTransparency = if on then 0 else 0.45
end

-- Panel modal con título y botón de cerrar. Devuelve (gui, contenido, cerrar).
function Theme.Modal(name: string, title: string, size: UDim2, color: Color3?): (ScreenGui, Frame, () -> ())
	local gui = Theme.Screen(name, 20)
	local dim = Theme.Frame(gui, UDim2.fromScale(1, 1), nil, Color3.new(0, 0, 0), 0.45)
	dim.Active = true
	local panel = Theme.Panel(gui, size, UDim2.fromScale(0.5, 0.5))
	local accent = color or Theme.Colors.Accent
	local bar = Theme.Frame(panel, UDim2.new(1, 0, 0, 6), nil, accent)
	Theme.Corner(bar, 3)
	Theme.Label(panel, title, UDim2.new(1, -110, 0, 44), UDim2.fromOffset(20, 12), { Font = Theme.FontHeavy, AlignX = Enum.TextXAlignment.Left, Max = 30 })
	local content = Theme.Frame(panel, UDim2.new(1, -40, 1, -76), UDim2.fromOffset(20, 62), Color3.new(), 1)
	local closed = false
	local function close()
		if closed then
			return
		end
		closed = true
		local s = panel:FindFirstChildOfClass("UIScale")
		if s then
			TweenService:Create(s, TweenInfo.new(0.12), { Scale = 0.9 }):Play()
		end
		task.delay(0.1, function()
			gui:Destroy()
		end)
	end
	Theme.Button(panel, "✕", UDim2.fromOffset(40, 40), UDim2.new(1, -54, 0, 14), Theme.Colors.Panel2, close)
	local scale = Instance.new("UIScale")
	scale.Scale = 0.85
	scale.Parent = panel
	TweenService:Create(scale, TweenInfo.new(0.22, Enum.EasingStyle.Back, Enum.EasingDirection.Out), { Scale = 1 }):Play()
	-- adaptar a pantallas pequeñas
	local camera = workspace.CurrentCamera
	local function fit()
		local vp = camera.ViewportSize
		local w = size.X.Offset + size.X.Scale * vp.X
		local h = size.Y.Offset + size.Y.Scale * vp.Y
		local f = math.min(1, (vp.X - 20) / math.max(w, 1), (vp.Y - 20) / math.max(h, 1))
		panel.Size = UDim2.fromOffset(w * f, h * f)
	end
	if size.X.Scale == 0 and size.Y.Scale == 0 then
		fit()
		camera:GetPropertyChangedSignal("ViewportSize"):Connect(fit)
	end
	return gui, content, close
end

function Theme.Bar(parent: Instance, size: UDim2, pos: UDim2, color: Color3): (Frame, Frame)
	local back = Theme.Frame(parent, size, pos, Color3.fromRGB(20, 18, 28), 0.1)
	Theme.Corner(back, 8)
	Theme.Stroke(back, Color3.fromRGB(0, 0, 0), 1.5, 0.3)
	local fill = Theme.Frame(back, UDim2.fromScale(1, 1), nil, color)
	Theme.Corner(fill, 8)
	local g = Instance.new("UIGradient")
	g.Color = ColorSequence.new(Color3.new(1, 1, 1), Color3.fromRGB(170, 170, 180))
	g.Rotation = 90
	g.Parent = fill
	return back, fill
end

function Theme.SetBar(fill: Frame, ratio: number, instant: boolean?)
	ratio = math.clamp(ratio, 0, 1)
	if instant then
		fill.Size = UDim2.fromScale(ratio, 1)
	else
		TweenService:Create(fill, TweenInfo.new(0.2, Enum.EasingStyle.Quad), { Size = UDim2.fromScale(ratio, 1) }):Play()
	end
end

return Theme
