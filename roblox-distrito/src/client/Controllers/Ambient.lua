-- Ambiente local: objetos que giran/flotan, luces que parpadean, música por zona
-- y visibilidad de avisos (ProximityPrompts) según quién es dueño de un puesto.

local Players = game:GetService("Players")
local RunService = game:GetService("RunService")
local SoundService = game:GetService("SoundService")
local TweenService = game:GetService("TweenService")
local CollectionService = game:GetService("CollectionService")

local Shared = game:GetService("ReplicatedStorage"):WaitForChild("Shared")
local Config = require(Shared.Config)
local HUD = require(script.Parent.HUD)

local Ambient = {}
local player = Players.LocalPlayer

local spinners = {} -- [BasePart] = { base, speed, bob }
local flickers = {} -- [BasePart] = lights
local music: Sound? = nil

local function track(inst: Instance)
	if inst:IsA("BasePart") then
		if inst:GetAttribute("Spin") then
			spinners[inst] = { Base = inst.CFrame, Speed = inst:GetAttribute("Spin"), Bob = inst:GetAttribute("Bob") or 0 }
		end
		if inst:GetAttribute("Flicker") then
			local lights = {}
			for _, c in inst:GetChildren() do
				if c:IsA("Light") then
					table.insert(lights, { Light = c, Base = c.Brightness })
				end
			end
			flickers[inst] = lights
		end
	elseif inst:IsA("ProximityPrompt") then
		if inst:GetAttribute("OwnerOnly") or inst:GetAttribute("OthersOnly") then
			CollectionService:AddTag(inst, "OwnerPrompt")
		end
	end
end

local function updateOwnerPrompts()
	for _, p in CollectionService:GetTagged("OwnerPrompt") do
		local prompt = p :: ProximityPrompt
		local owner = prompt:GetAttribute("OwnerId")
		local mine = owner == player.UserId
		local style = if prompt:GetAttribute("OwnerOnly") then (if mine then Enum.ProximityPromptStyle.Default else nil) else (if mine then nil else Enum.ProximityPromptStyle.Default)
		-- no se puede cambiar Enabled sin pisar al servidor: usamos el límite de distancia local
		if style then
			prompt.MaxActivationDistance = 9
		else
			prompt.MaxActivationDistance = 0
		end
	end
end

local function playZoneMusic(zone: string?)
	local id = zone and Config.Sounds.Music[zone] or ""
	if music then
		local old = music
		music = nil
		TweenService:Create(old, TweenInfo.new(1.2), { Volume = 0 }):Play()
		task.delay(1.3, function()
			old:Destroy()
		end)
	end
	if id ~= "" then
		local s = Instance.new("Sound")
		s.SoundId = id
		s.Looped = true
		s.Volume = 0
		s.Parent = SoundService
		s:Play()
		TweenService:Create(s, TweenInfo.new(1.5), { Volume = 0.35 }):Play()
		music = s
	end
end

function Ambient.Start()
	local root = workspace:WaitForChild("Distrito", 60)
	if not root then
		return
	end
	-- esperar a que el mapa termine de replicarse
	local t = 0
	while not workspace:GetAttribute("WorldReady") and t < 30 do
		t += task.wait(0.5)
	end
	for _, d in root:GetDescendants() do
		track(d)
	end
	root.DescendantAdded:Connect(track)

	-- atributo OwnerId cambia en el servidor -> refrescar
	task.spawn(function()
		while true do
			updateOwnerPrompts()
			task.wait(0.5)
		end
	end)

	local clock = 0
	RunService.RenderStepped:Connect(function(dt)
		clock += dt
		for part, s in spinners do
			if not part.Parent then
				spinners[part] = nil
				continue
			end
			part.CFrame = s.Base * CFrame.new(0, math.sin(clock * 1.6) * s.Bob, 0) * CFrame.Angles(0, math.rad(clock * s.Speed), 0)
		end
	end)
	task.spawn(function()
		while true do
			task.wait(0.08)
			for part, lights in flickers do
				if not part.Parent then
					flickers[part] = nil
					continue
				end
				local on = math.random() > 0.06
				local k = if on then (0.85 + math.random() * 0.3) else 0.1
				for _, l in lights do
					l.Light.Brightness = l.Base * k
				end
			end
		end
	end)

	HUD.OnZone(playZoneMusic)
end

return Ambient
