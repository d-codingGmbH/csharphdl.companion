accellera_cdc::set_module -name LevelSynchronizer
accellera_cdc::set_port -name DestinationClock -direction input -type clock
accellera_cdc::set_port -name DestinationReady -direction output -type data -associated_from_clocks DestinationClock -logic combo
accellera_cdc::set_port -name DestinationValue -direction output -type data -associated_from_clocks DestinationClock -logic internal_sync
accellera_cdc::set_port -name ResetRequest -direction input -type data -associated_to_clocks {DestinationClock SourceClock} -associated_outputs {DestinationReady SourceReady} -logic combo
accellera_cdc::set_port -name SourceClock -direction input -type clock
accellera_cdc::set_port -name SourceReady -direction output -type data -associated_from_clocks SourceClock -logic combo
accellera_cdc::set_port -name SourceRegistered -direction output -type data -associated_from_clocks SourceClock
accellera_cdc::set_port -name Value -direction input -type data -associated_to_clocks SourceClock
accellera_cdc::set_clock_group -name destination -clocks {DestinationClock}
accellera_cdc::set_clock_group -name source -clocks {SourceClock}
