param([ValidateRange(0,100000)][int]$Minutes=100,[ValidateRange(0,100)][decimal]$AgentUSD=0.105)
# Illustrative inbound-only USD. Excludes tax, transfer, add-ons and rounding.
foreach($offer in @(@('GB mobile',2.50d),@('IE local',1.80d),@('GB local',1.15d))){
    $usage=$Minutes*(0.006d+$AgentUSD)
    [pscustomobject]@{Number=$offer[0];RentUSD=$offer[1];Minutes=$Minutes;MonthlyUSD=[math]::Round(($offer[1]+$usage),2,[MidpointRounding]::AwayFromZero)}
}
