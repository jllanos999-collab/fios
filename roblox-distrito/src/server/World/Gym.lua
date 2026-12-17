--!strict
-- Gimnasio Puño de Hierro: dos rings, sacos de entrenamiento, gradas y kiosco de estilos.

local Shared = game:GetService("ReplicatedStorage"):WaitForChild("Shared")
local Config = require(Shared.Config)
local Build = require(script.Parent.Build)

local Gym = {}

export type RingInfo = {
	Name: string,
	Center: Vector3, -- superficie del cuadrilátero
	Red: CFrame,
	Blue: CFrame,
	RedPrompt: ProximityPrompt,
	BluePrompt: ProximityPrompt,
	SparPrompt: ProximityPrompt,
	Board: TextLabel,
	Exit: Vector3,
}

export type BagInfo = {
	Bag: BasePart,
	Pivot: CFrame,
	Prompt: ProximityPrompt,
}

export type GymInfo = {
	Rings: { RingInfo },
	Bags: { BagInfo },
	StylePrompt: ProximityPrompt,
	Leaderboard: Frame,
}

local RED = Color3.fromRGB(230, 50, 60)
local BLUE = Color3.fromRGB(50, 110, 240)

local function ring(parent: Instance, name: string, center: Vector3): RingInfo
	local model = Build.Model(name, parent)
	local size = 26
	local h = 3
	Build.Part({ Name = "Platform", Size = Vector3.new(size + 4, h, size + 4), Position = center + Vector3.new(0, h / 2, 0), Color = Color3.fromRGB(26, 26, 32), Material = Enum.Material.SmoothPlastic, Parent = model })
	Build.Part({ Name = "Canvas", Size = Vector3.new(size, 0.3, size), Position = center + Vector3.new(0, h + 0.15, 0), Color = Color3.fromRGB(230, 226, 214), Material = Enum.Material.Fabric, Parent = model })
	local logo = Build.Part({ Name = "Logo", Size = Vector3.new(12, 0.05, 12), Position = center + Vector3.new(0, h + 0.33, 0), Transparency = 1, CanCollide = false, Parent = model })
	Build.Sign({ Part = logo, Face = Enum.NormalId.Top, Text = "PUÑO DE HIERRO", TextColor = Color3.fromRGB(200, 40, 50), Font = Enum.Font.GothamBlack })
	-- skirt
	for _, s: any in { { Vector3.new(0, 0, 1), RED }, { Vector3.new(0, 0, -1), BLUE }, { Vector3.new(1, 0, 0), RED }, { Vector3.new(-1, 0, 0), BLUE } } do
		local dir: Vector3 = s[1]
		local col: Color3 = s[2]
		Build.Part({
			Name = "Skirt",
			Size = Vector3.new(if dir.X ~= 0 then 0.2 else size + 4, h - 0.2, if dir.Z ~= 0 then 0.2 else size + 4),
			Position = center + dir * ((size + 4) / 2 + 0.1) + Vector3.new(0, h / 2, 0),
			Color = col,
			Material = Enum.Material.Fabric,
			Parent = model,
		})
	end
	-- postes y cuerdas
	local half = size / 2
	local corners = {
		Vector3.new(half, 0, half),
		Vector3.new(-half, 0, half),
		Vector3.new(-half, 0, -half),
		Vector3.new(half, 0, -half),
	}
	local postColors = { RED, Color3.fromRGB(240, 240, 240), BLUE, Color3.fromRGB(240, 240, 240) }
	for i, c in corners do
		Build.Part({ Name = "Post", Size = Vector3.new(1, 6, 1), Position = center + c + Vector3.new(0, h + 3, 0), Color = postColors[i], Material = Enum.Material.SmoothPlastic, Parent = model })
	end
	for i = 1, 4 do
		local a = corners[i]
		local b = corners[i % 4 + 1]
		for level = 1, 3 do
			local y = h + 1.2 + level * 1.3
			local pa = center + a + Vector3.new(0, y, 0)
			local pb = center + b + Vector3.new(0, y, 0)
			local rope = Build.Part({
				Name = "Rope",
				Size = Vector3.new(0.25, 0.25, (pb - pa).Magnitude),
				CFrame = CFrame.lookAt((pa + pb) / 2, pb),
				Color = if level == 2 then Color3.fromRGB(240, 240, 240) else RED,
				Material = Enum.Material.Neon,
				CanCollide = false,
				Parent = model,
			})
			rope.CastShadow = false
		end
		-- pared invisible del ring
		local mid = (a + b) / 2
		local along = (b - a).Unit
		Build.Part({
			Name = "RingWall",
			Size = Vector3.new(if math.abs(along.X) > 0.5 then size else 1, 14, if math.abs(along.Z) > 0.5 then size else 1),
			Position = center + mid + Vector3.new(0, h + 7, 0),
			Transparency = 1,
			Parent = model,
		})
	end
	-- foco superior
	local lamp = Build.Part({ Name = "Lamp", Size = Vector3.new(14, 0.6, 14), Position = center + Vector3.new(0, 22, 0), Color = Color3.fromRGB(255, 250, 230), Material = Enum.Material.Neon, CanCollide = false, Parent = model })
	local spot = Instance.new("SpotLight")
	spot.Face = Enum.NormalId.Bottom
	spot.Angle = 80
	spot.Range = 30
	spot.Brightness = 4
	spot.Shadows = true
	spot.Parent = lamp

	-- esquinas para unirse (fuera del ring, lado frontal)
	local function pad(color: Color3, label: string, offsetX: number): ProximityPrompt
		local p = Build.Part({
			Name = label .. "Pad",
			Size = Vector3.new(5, 0.4, 5),
			Position = center + Vector3.new(offsetX, 1.2, half + 7),
			Color = color,
			Material = Enum.Material.Neon,
			Parent = model,
		})
		p.CastShadow = false
		local prompt = Build.Prompt(p, "Unirse", "Esquina " .. label, 0, 9)
		Build.Billboard(p, "ESQUINA " .. string.upper(label), color, Vector3.new(0, 3.5, 0), UDim2.fromScale(8, 1.6))
		return prompt
	end
	local redPrompt = pad(RED, "Roja", -6)
	local bluePrompt = pad(BLUE, "Azul", 6)
	local sparPart = Build.Part({
		Name = "SparringPost",
		Size = Vector3.new(2, 4, 2),
		Position = center + Vector3.new(0, 3, half + 10),
		Color = Color3.fromRGB(240, 200, 60),
		Material = Enum.Material.Metal,
		Parent = model,
	})
	local spar = Build.Prompt(sparPart, "Pelear contra Sparring", "Robot de práctica", 0.4, 9)
	spar.KeyboardKeyCode = Enum.KeyCode.G
	spar.UIOffset = Vector2.new(0, 60)

	-- marcador
	local boardPart = Build.Part({ Name = "Scoreboard", Size = Vector3.new(16, 5, 0.5), CFrame = CFrame.lookAt(center + Vector3.new(0, 16, half + 3), center + Vector3.new(0, 16, half + 10)), Color = Color3.fromRGB(14, 14, 18), Parent = model })
	local gui = Build.Sign({ Part = boardPart, Text = name .. " · Libre", TextColor = Color3.fromRGB(255, 240, 200), Glow = true })
	local back = Build.Sign({ Part = boardPart, Face = Enum.NormalId.Back, Text = name, TextColor = Color3.fromRGB(255, 240, 200), Glow = true })
	back.Name = "BackSign"
	local label = gui:FindFirstChildOfClass("TextLabel") :: TextLabel
	local backLabel = back:FindFirstChildOfClass("TextLabel") :: TextLabel
	label:GetPropertyChangedSignal("Text"):Connect(function()
		backLabel.Text = label.Text
	end)

	local top = center.Y + h + 0.3
	return {
		Name = name,
		Center = Vector3.new(center.X, top, center.Z),
		Red = CFrame.lookAt(Vector3.new(center.X + half - 4, top + 3, center.Z + half - 4), Vector3.new(center.X, top + 3, center.Z)),
		Blue = CFrame.lookAt(Vector3.new(center.X - half + 4, top + 3, center.Z - half + 4), Vector3.new(center.X, top + 3, center.Z)),
		RedPrompt = redPrompt,
		BluePrompt = bluePrompt,
		SparPrompt = spar,
		Board = label,
		Exit = center + Vector3.new(0, 4, half + 13),
	}
end

function Gym.Build(root: Instance): GymInfo
	local zone = Config.Zones.Gym
	local c = zone.Center
	local folder = Build.Folder("Gym", root)
	Build.Room({
		Center = c,
		Size = Vector3.new(116, 26, 96),
		Wall = 2,
		WallColor = Color3.fromRGB(64, 50, 48),
		WallMaterial = Enum.Material.Brick,
		FloorColor = Color3.fromRGB(70, 62, 58),
		FloorMaterial = Enum.Material.Rubber,
		DoorWidth = 18,
		DoorHeight = 16,
		DoorSide = "Front",
		Parent = folder,
	})
	-- fachada
	Build.NeonSign("PUÑO DE HIERRO", CFrame.lookAt(c + Vector3.new(0, 22, 49.4), c + Vector3.new(0, 22, 60)), Vector3.new(40, 6, 0.6), zone.Color, folder)
	local sub = Build.Part({ Name = "GymSub", Size = Vector3.new(26, 2.4, 0.4), CFrame = CFrame.lookAt(c + Vector3.new(0, 18, 49.3), c + Vector3.new(0, 18, 60)), Color = Color3.fromRGB(16, 16, 20), Parent = folder })
	Build.Sign({ Part = sub, Text = "GIMNASIO DE BOXEO · DESDE 1987", TextColor = Color3.fromRGB(255, 230, 210), Glow = true })

	local rings = {
		ring(folder, "Ring 1", c + Vector3.new(-28, 1, -12)),
		ring(folder, "Ring 2", c + Vector3.new(28, 1, -12)),
	}

	-- sacos de boxeo contra la pared trasera
	local bags: { any } = {}
	for i = 0, 5 do
		local x = c.X - 45 + i * 18
		local z = c.Z - 40
		if math.abs(x - c.X) > 4 then
			local top = Vector3.new(x, 16, z)
			Build.Part({ Name = "BagMount", Size = Vector3.new(4, 0.6, 0.6), Position = top + Vector3.new(0, 0.3, 0), Color = Color3.fromRGB(40, 40, 44), Material = Enum.Material.Metal, Parent = folder })
			local chain = Build.Part({ Name = "Chain", Size = Vector3.new(0.25, 4, 0.25), Position = top - Vector3.new(0, 2, 0), Color = Color3.fromRGB(150, 150, 155), Material = Enum.Material.Metal, CanCollide = false, Parent = folder })
			local bag = Build.Part({
				Name = "PunchingBag",
				Shape = Enum.PartType.Cylinder,
				Size = Vector3.new(6.5, 3, 3),
				CFrame = CFrame.new(top - Vector3.new(0, 7.25, 0)) * CFrame.Angles(0, 0, math.rad(90)),
				Color = if i % 2 == 0 then Color3.fromRGB(170, 30, 36) else Color3.fromRGB(30, 30, 34),
				Material = Enum.Material.Leather,
				Parent = folder,
			})
			local prompt = Build.Prompt(bag, "Entrenar", "Saco de boxeo", 0, 9)
			table.insert(bags, { Bag = bag, Pivot = CFrame.new(top), Prompt = prompt })
			chain:SetAttribute("BagIndex", #bags)
			chain.Name = "Chain" .. #bags
			bag:SetAttribute("BagIndex", #bags)
		end
	end

	-- gradas a los costados
	for _, side in { -1, 1 } do
		for step = 0, 3 do
			Build.Part({
				Name = "Bleacher",
				Size = Vector3.new(4, 1.2 + step * 1.2, 60),
				Position = c + Vector3.new(side * (40 + step * 4), 1 + (1.2 + step * 1.2) / 2, 8),
				Color = if step % 2 == 0 then Color3.fromRGB(90, 30, 34) else Color3.fromRGB(60, 22, 26),
				Material = Enum.Material.Wood,
				Parent = folder,
			})
		end
	end

	-- kiosco de estilos
	local kiosk = Build.Part({ Name = "StyleKiosk", Size = Vector3.new(6, 7, 2), Position = c + Vector3.new(-40, 4.5, 38), Color = Color3.fromRGB(24, 24, 30), Material = Enum.Material.SmoothPlastic, Parent = folder })
	Build.Sign({ Part = kiosk, Face = Enum.NormalId.Front, Text = "ELIGE TU ESTILO\n🥊", TextColor = Color3.fromRGB(255, 120, 120), Glow = true })
	local stylePrompt = Build.Prompt(kiosk, "Elegir estilo", "Entrenador", 0, 10)

	-- tablón de campeones
	local lbPart = Build.Part({ Name = "Leaderboard", Size = Vector3.new(16, 12, 0.6), Position = c + Vector3.new(40, 9, 46.5), Color = Color3.fromRGB(16, 16, 20), Parent = folder })
	local lbGui = Instance.new("SurfaceGui")
	lbGui.Face = Enum.NormalId.Front
	lbGui.SizingMode = Enum.SurfaceGuiSizingMode.PixelsPerStud
	lbGui.PixelsPerStud = 30
	lbGui.LightInfluence = 0
	lbGui.Parent = lbPart
	local lb = Instance.new("Frame")
	lb.Size = UDim2.fromScale(1, 1)
	lb.BackgroundColor3 = Color3.fromRGB(16, 12, 14)
	lb.Parent = lbGui

	-- carteles motivacionales y luces
	local quotes = { "NO SE PIERDE: SE APRENDE", "LA GUARDIA ARRIBA", "UN ROUND MÁS" }
	for i, q in quotes do
		local p = Build.Part({ Name = "Poster", Size = Vector3.new(14, 3, 0.3), Position = c + Vector3.new(-58 + 0.4, 14, -30 + i * 18), Color = Color3.fromRGB(20, 20, 24), Parent = folder })
		p.CFrame = CFrame.lookAt(p.Position, p.Position + Vector3.new(1, 0, 0))
		Build.Sign({ Part = p, Text = q, TextColor = Color3.fromRGB(255, 210, 120), Glow = true })
	end
	for i = 0, 2 do
		local lamp = Build.Part({ Name = "CeilingLamp", Size = Vector3.new(30, 0.4, 2), Position = c + Vector3.new(0, 26, -32 + i * 32), Color = Color3.fromRGB(255, 244, 220), Material = Enum.Material.Neon, CanCollide = false, Parent = folder })
		Build.Light(lamp, Color3.fromRGB(255, 236, 210), 40, 1.2)
	end

	return { Rings = rings, Bags = bags, StylePrompt = stylePrompt, Leaderboard = lb }
end

return Gym
