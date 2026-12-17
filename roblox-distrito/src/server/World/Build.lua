--!strict
-- Utilidades para construir el mapa por código con un estilo coherente.

local Build = {}

export type PartProps = {
	Name: string?,
	Size: Vector3,
	CFrame: CFrame?,
	Position: Vector3?,
	Color: Color3?,
	Material: Enum.Material?,
	Shape: Enum.PartType?,
	Transparency: number?,
	CanCollide: boolean?,
	CanQuery: boolean?,
	CanTouch: boolean?,
	Reflectance: number?,
	CastShadow: boolean?,
	Parent: Instance?,
}

function Build.Part(p: PartProps): Part
	local part = Instance.new("Part")
	part.Anchored = true
	part.TopSurface = Enum.SurfaceType.Smooth
	part.BottomSurface = Enum.SurfaceType.Smooth
	part.Name = p.Name or "Part"
	part.Size = p.Size
	if p.Shape then
		part.Shape = p.Shape
	end
	if p.CFrame then
		part.CFrame = p.CFrame
	elseif p.Position then
		part.Position = p.Position
	end
	part.Color = p.Color or Color3.fromRGB(160, 160, 160)
	part.Material = p.Material or Enum.Material.SmoothPlastic
	part.Transparency = p.Transparency or 0
	part.Reflectance = p.Reflectance or 0
	if p.CanCollide ~= nil then
		part.CanCollide = p.CanCollide
	end
	if p.CanQuery ~= nil then
		part.CanQuery = p.CanQuery
	end
	if p.CanTouch ~= nil then
		part.CanTouch = p.CanTouch
	end
	if p.CastShadow ~= nil then
		part.CastShadow = p.CastShadow
	end
	part.Parent = p.Parent
	return part
end

function Build.Folder(name: string, parent: Instance): Folder
	local f = Instance.new("Folder")
	f.Name = name
	f.Parent = parent
	return f
end

function Build.Model(name: string, parent: Instance): Model
	local m = Instance.new("Model")
	m.Name = name
	m.Parent = parent
	return m
end

-- Caja hueca (suelo, paredes y techo opcional) con una puerta en la pared frontal (+Z local).
export type RoomOpts = {
	Center: Vector3,
	Size: Vector3, -- interior
	Wall: number?,
	WallColor: Color3?,
	WallMaterial: Enum.Material?,
	FloorColor: Color3?,
	FloorMaterial: Enum.Material?,
	Roof: boolean?,
	RoofColor: Color3?,
	DoorWidth: number?,
	DoorHeight: number?,
	DoorSide: string?, -- "Front" (+Z) | "Back" | "Left" | "Right"
	Parent: Instance,
}

function Build.Room(o: RoomOpts): Model
	local model = Build.Model("Room", o.Parent)
	local w = o.Wall or 2
	local c = o.Center
	local s = o.Size
	local wallColor = o.WallColor or Color3.fromRGB(60, 60, 70)
	local wallMat = o.WallMaterial or Enum.Material.Concrete
	local doorW = o.DoorWidth or 14
	local doorH = o.DoorHeight or 14
	local side = o.DoorSide or "Front"

	Build.Part({
		Name = "Floor",
		Size = Vector3.new(s.X + w * 2, 1, s.Z + w * 2),
		Position = c + Vector3.new(0, 0.5, 0),
		Color = o.FloorColor or Color3.fromRGB(90, 90, 95),
		Material = o.FloorMaterial or Enum.Material.WoodPlanks,
		Parent = model,
	})

	local function wall(name: string, size: Vector3, pos: Vector3)
		Build.Part({ Name = name, Size = size, Position = pos, Color = wallColor, Material = wallMat, Parent = model })
	end

	local h = s.Y
	local y = c.Y + 1 + h / 2
	-- pared con hueco de puerta: se divide en 3 piezas
	local function doorWall(name: string, along: string, fixed: number, length: number)
		local side1 = (length - doorW) / 2
		local topH = h - doorH
		if along == "X" then
			wall(name .. "A", Vector3.new(side1, h, w), Vector3.new(c.X - doorW / 2 - side1 / 2, y, fixed))
			wall(name .. "B", Vector3.new(side1, h, w), Vector3.new(c.X + doorW / 2 + side1 / 2, y, fixed))
			wall(name .. "Top", Vector3.new(doorW, topH, w), Vector3.new(c.X, c.Y + 1 + doorH + topH / 2, fixed))
		else
			wall(name .. "A", Vector3.new(w, h, side1), Vector3.new(fixed, y, c.Z - doorW / 2 - side1 / 2))
			wall(name .. "B", Vector3.new(w, h, side1), Vector3.new(fixed, y, c.Z + doorW / 2 + side1 / 2))
			wall(name .. "Top", Vector3.new(w, topH, doorW), Vector3.new(fixed, c.Y + 1 + doorH + topH / 2, c.Z))
		end
	end

	local fullX = s.X + w * 2
	local frontZ = c.Z + s.Z / 2 + w / 2
	local backZ = c.Z - s.Z / 2 - w / 2
	local rightX = c.X + s.X / 2 + w / 2
	local leftX = c.X - s.X / 2 - w / 2

	if side == "Front" then
		doorWall("Front", "X", frontZ, fullX)
	else
		wall("Front", Vector3.new(fullX, h, w), Vector3.new(c.X, y, frontZ))
	end
	if side == "Back" then
		doorWall("Back", "X", backZ, fullX)
	else
		wall("Back", Vector3.new(fullX, h, w), Vector3.new(c.X, y, backZ))
	end
	if side == "Right" then
		doorWall("Right", "Z", rightX, s.Z)
	else
		wall("Right", Vector3.new(w, h, s.Z), Vector3.new(rightX, y, c.Z))
	end
	if side == "Left" then
		doorWall("Left", "Z", leftX, s.Z)
	else
		wall("Left", Vector3.new(w, h, s.Z), Vector3.new(leftX, y, c.Z))
	end

	if o.Roof ~= false then
		Build.Part({
			Name = "Roof",
			Size = Vector3.new(fullX + 2, 1.5, s.Z + w * 2 + 2),
			Position = Vector3.new(c.X, c.Y + 1 + h + 0.75, c.Z),
			Color = o.RoofColor or Color3.fromRGB(40, 40, 46),
			Material = Enum.Material.Concrete,
			Parent = model,
		})
	end
	return model
end

-- Texto en una cara de una pieza (letreros).
export type SignOpts = {
	Part: BasePart,
	Face: Enum.NormalId?,
	Text: string,
	TextColor: Color3?,
	Font: Enum.Font?,
	Stroke: Color3?,
	Background: Color3?,
	BackgroundTransparency: number?,
	PixelsPerStud: number?,
	Glow: boolean?,
}

function Build.Sign(o: SignOpts): SurfaceGui
	local gui = Instance.new("SurfaceGui")
	gui.Face = o.Face or Enum.NormalId.Front
	gui.SizingMode = Enum.SurfaceGuiSizingMode.PixelsPerStud
	gui.PixelsPerStud = o.PixelsPerStud or 40
	gui.LightInfluence = if o.Glow then 0 else 1
	if o.Glow then
		gui.Brightness = 2
	end
	gui.Parent = o.Part
	local label = Instance.new("TextLabel")
	label.Size = UDim2.fromScale(1, 1)
	label.BackgroundColor3 = o.Background or Color3.new(0, 0, 0)
	label.BackgroundTransparency = o.BackgroundTransparency or 1
	label.Text = o.Text
	label.TextScaled = true
	label.Font = o.Font or Enum.Font.GothamBlack
	label.TextColor3 = o.TextColor or Color3.new(1, 1, 1)
	if o.Stroke then
		label.TextStrokeColor3 = o.Stroke
		label.TextStrokeTransparency = 0.3
	end
	local pad = Instance.new("UIPadding")
	pad.PaddingLeft = UDim.new(0.04, 0)
	pad.PaddingRight = UDim.new(0.04, 0)
	pad.PaddingTop = UDim.new(0.08, 0)
	pad.PaddingBottom = UDim.new(0.08, 0)
	pad.Parent = label
	label.Parent = gui
	return gui
end

-- Letrero de neón: placa oscura + texto brillante + luz.
function Build.NeonSign(text: string, cf: CFrame, size: Vector3, color: Color3, parent: Instance): Part
	local board = Build.Part({
		Name = "NeonSign",
		Size = size,
		CFrame = cf,
		Color = Color3.fromRGB(18, 18, 24),
		Material = Enum.Material.SmoothPlastic,
		Parent = parent,
	})
	Build.Sign({ Part = board, Text = text, TextColor = color, Stroke = color:Lerp(Color3.new(1, 1, 1), 0.5), Glow = true })
	local trim = Build.Part({
		Name = "Trim",
		Size = Vector3.new(size.X + 0.4, 0.3, size.Z + 0.2),
		CFrame = cf * CFrame.new(0, -size.Y / 2 - 0.15, 0),
		Color = color,
		Material = Enum.Material.Neon,
		CanCollide = false,
		Parent = parent,
	})
	trim.CastShadow = false
	local light = Instance.new("SurfaceLight")
	light.Face = Enum.NormalId.Front
	light.Color = color
	light.Brightness = 2
	light.Range = 14
	light.Parent = board
	return board
end

function Build.Light(part: BasePart, color: Color3, range: number, brightness: number?): PointLight
	local l = Instance.new("PointLight")
	l.Color = color
	l.Range = range
	l.Brightness = brightness or 1.5
	l.Shadows = false
	l.Parent = part
	return l
end

function Build.Prompt(parent: Instance, action: string, object: string, hold: number?, distance: number?): ProximityPrompt
	local p = Instance.new("ProximityPrompt")
	p.ActionText = action
	p.ObjectText = object
	p.HoldDuration = hold or 0
	p.MaxActivationDistance = distance or 10
	p.RequiresLineOfSight = false
	p.Parent = parent
	return p
end

function Build.Billboard(parent: Instance, text: string, color: Color3, offset: Vector3?, size: UDim2?): (BillboardGui, TextLabel)
	local bb = Instance.new("BillboardGui")
	bb.Size = size or UDim2.fromScale(10, 2.4)
	bb.StudsOffset = offset or Vector3.new(0, 4, 0)
	bb.AlwaysOnTop = false
	bb.LightInfluence = 0
	bb.MaxDistance = 140
	bb.Parent = parent
	local t = Instance.new("TextLabel")
	t.Size = UDim2.fromScale(1, 1)
	t.BackgroundTransparency = 1
	t.Font = Enum.Font.GothamBlack
	t.TextScaled = true
	t.Text = text
	t.TextColor3 = color
	t.TextStrokeTransparency = 0.2
	t.Parent = bb
	return bb, t
end

-- Generador pseudoaleatorio con semilla para que la ciudad sea siempre igual.
Build.Rng = Random.new(20261216)

function Build.Weld(a: BasePart, b: BasePart): WeldConstraint
	local w = Instance.new("WeldConstraint")
	w.Part0 = a
	w.Part1 = b
	w.Parent = a
	return w
end

return Build
