-- Efectos visuales compartidos: chispas de impacto, números flotantes, sacudida de cámara, destellos.

local Players = game:GetService("Players")
local RunService = game:GetService("RunService")
local TweenService = game:GetService("TweenService")
local Debris = game:GetService("Debris")

local Effects = {}

local player = Players.LocalPlayer
local shake = 0

function Effects.Burst(pos: Vector3, color: Color3, count: number?, size: number?)
	local att = Instance.new("Attachment")
	att.WorldPosition = pos
	att.Parent = workspace.Terrain
	local p = Instance.new("ParticleEmitter")
	p.Color = ColorSequence.new(color, Color3.new(1, 1, 1))
	p.LightEmission = 1
	p.LightInfluence = 0
	p.Size = NumberSequence.new({ NumberSequenceKeypoint.new(0, (size or 1) * 0.5), NumberSequenceKeypoint.new(1, 0) })
	p.Transparency = NumberSequence.new({ NumberSequenceKeypoint.new(0, 0), NumberSequenceKeypoint.new(1, 1) })
	p.Lifetime = NumberRange.new(0.15, 0.35)
	p.Speed = NumberRange.new(12, 24)
	p.SpreadAngle = Vector2.new(180, 180)
	p.Drag = 6
	p.Rate = 0
	p.Parent = att
	p:Emit(count or 14)
	local l = Instance.new("PointLight")
	l.Color = color
	l.Range = 10
	l.Brightness = 4
	l.Parent = att
	TweenService:Create(l, TweenInfo.new(0.2), { Brightness = 0 }):Play()
	Debris:AddItem(att, 0.6)
end

function Effects.Float(pos: Vector3, text: string, color: Color3, big: boolean?)
	local att = Instance.new("Attachment")
	att.WorldPosition = pos
	att.Parent = workspace.Terrain
	local bb = Instance.new("BillboardGui")
	bb.Size = if big then UDim2.fromOffset(260, 70) else UDim2.fromOffset(140, 44)
	bb.AlwaysOnTop = true
	bb.LightInfluence = 0
	bb.Adornee = att
	bb.MaxDistance = 120
	bb.Parent = att
	local l = Instance.new("TextLabel")
	l.Size = UDim2.fromScale(1, 1)
	l.BackgroundTransparency = 1
	l.Text = text
	l.TextScaled = true
	l.Font = Enum.Font.GothamBlack
	l.TextColor3 = color
	l.TextStrokeTransparency = 0.2
	l.Parent = bb
	local scale = Instance.new("UIScale")
	scale.Scale = 0.4
	scale.Parent = l
	TweenService:Create(scale, TweenInfo.new(0.18, Enum.EasingStyle.Back, Enum.EasingDirection.Out), { Scale = 1 }):Play()
	TweenService:Create(bb, TweenInfo.new(0.9, Enum.EasingStyle.Quad), { StudsOffsetWorldSpace = Vector3.new(math.random(-10, 10) / 10, 3, 0) }):Play()
	task.delay(0.55, function()
		TweenService:Create(l, TweenInfo.new(0.35), { TextTransparency = 1, TextStrokeTransparency = 1 }):Play()
	end)
	Debris:AddItem(att, 1)
end

function Effects.Shake(amount: number)
	shake = math.max(shake, amount)
end

-- Destello de pantalla (rojo al recibir golpe, blanco en disparos, etc.)
local flashGui: ScreenGui? = nil
function Effects.Flash(color: Color3, strength: number, duration: number?)
	if not flashGui then
		local g = Instance.new("ScreenGui")
		g.Name = "Flash"
		g.IgnoreGuiInset = true
		g.DisplayOrder = 50
		g.ResetOnSpawn = false
		g.Parent = player:WaitForChild("PlayerGui")
		flashGui = g
	end
	local f = Instance.new("Frame")
	f.Size = UDim2.fromScale(1, 1)
	f.BorderSizePixel = 0
	f.BackgroundColor3 = color
	f.BackgroundTransparency = 1 - strength
	f.Parent = flashGui
	TweenService:Create(f, TweenInfo.new(duration or 0.35), { BackgroundTransparency = 1 }):Play()
	Debris:AddItem(f, (duration or 0.35) + 0.05)
end

function Effects.Tracer(from: Vector3, to: Vector3, color: Color3, width: number?)
	local dist = (to - from).Magnitude
	if dist < 0.5 then
		return
	end
	local p = Instance.new("Part")
	p.Anchored = true
	p.CanCollide = false
	p.CanQuery = false
	p.CanTouch = false
	p.CastShadow = false
	p.Material = Enum.Material.Neon
	p.Color = color
	p.Size = Vector3.new(width or 0.08, width or 0.08, dist)
	p.CFrame = CFrame.lookAt((from + to) / 2, to)
	p.Parent = workspace.Terrain
	TweenService:Create(p, TweenInfo.new(0.12), { Transparency = 1, Size = Vector3.new(0.01, 0.01, dist) }):Play()
	Debris:AddItem(p, 0.15)
end

function Effects.Start()
	RunService:BindToRenderStep("DistritoShake", Enum.RenderPriority.Camera.Value + 1, function(dt)
		if shake > 0.001 then
			local cam = workspace.CurrentCamera
			local s = shake
			cam.CFrame = cam.CFrame * CFrame.Angles(math.rad((math.random() - 0.5) * s), math.rad((math.random() - 0.5) * s), 0)
			shake = math.max(0, shake - dt * 18)
		end
	end)
end

return Effects
