--!strict
-- Lleva la cuenta de en qué actividad está cada jugador (solo una a la vez)
-- y ofrece utilidades comunes: teletransporte, avisos, sonidos.

local Players = game:GetService("Players")

local Shared = game:GetService("ReplicatedStorage"):WaitForChild("Shared")
local Net = require(Shared.Net)

local ActivityService = {}

type Entry = { Name: string, Leave: (() -> ())? }
local current: { [Player]: Entry } = {}

function ActivityService.Get(player: Player): string?
	local e = current[player]
	return if e then e.Name else nil
end

function ActivityService.IsFree(player: Player): boolean
	return current[player] == nil
end

-- Registra una actividad. `leave` se llama si el jugador la abandona por fuera (viaje, salida, etc.).
function ActivityService.Set(player: Player, name: string, leave: (() -> ())?)
	current[player] = { Name = name, Leave = leave }
	player:SetAttribute("Activity", name)
end

-- Limpia la actividad sin llamar a `leave` (la propia actividad terminó).
function ActivityService.Clear(player: Player, name: string?)
	local e = current[player]
	if e and (name == nil or e.Name == name) then
		current[player] = nil
		player:SetAttribute("Activity", nil)
	end
end

-- Fuerza la salida de la actividad actual.
function ActivityService.Leave(player: Player)
	local e = current[player]
	if e then
		current[player] = nil
		player:SetAttribute("Activity", nil)
		if e.Leave then
			local ok, err = pcall(e.Leave :: () -> ())
			if not ok then
				warn("[Activity] error al salir de " .. e.Name .. ": " .. tostring(err))
			end
		end
	end
end

function ActivityService.Notify(player: Player, text: string, kind: string?)
	Net.Event("Notify"):FireClient(player, { Kind = kind or "Info", Text = text })
end

function ActivityService.NotifyAll(text: string, kind: string?)
	Net.Event("Notify"):FireAllClients({ Kind = kind or "Info", Text = text })
end

function ActivityService.Root(player: Player): BasePart?
	local char = player.Character
	if not char then
		return nil
	end
	return char:FindFirstChild("HumanoidRootPart") :: BasePart?
end

function ActivityService.Humanoid(player: Player): Humanoid?
	local char = player.Character
	if not char then
		return nil
	end
	return char:FindFirstChildOfClass("Humanoid")
end

function ActivityService.Teleport(player: Player, cf: CFrame)
	local char = player.Character
	if not char then
		return
	end
	local hum = char:FindFirstChildOfClass("Humanoid")
	if hum and hum.SeatPart then
		hum.Sit = false
		local weld = hum.SeatPart:FindFirstChild("SeatWeld")
		if weld then
			weld:Destroy()
		end
	end
	char:PivotTo(cf)
	local root = char:FindFirstChild("HumanoidRootPart") :: BasePart?
	if root then
		root.AssemblyLinearVelocity = Vector3.zero
	end
end

function ActivityService.Start()
	Players.PlayerRemoving:Connect(function(player)
		ActivityService.Leave(player)
	end)
end

return ActivityService
