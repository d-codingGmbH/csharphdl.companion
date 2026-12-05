library ieee;use ieee.std_logic_1164.all;
entity bank_if is generic(N:integer:=2;MODE:integer:=0);
port(Clock,Reset:in std_ulogic;Enable:in std_ulogic_vector(3 downto 0);Data:in std_ulogic_vector(31 downto 0);Output:out std_ulogic_vector(31 downto 0));end;
architecture rtl of bank_if is begin
assert N>=0 and N<=4 and MODE>=0 and MODE<=1 report "invalid configuration" severity failure;
lanes:for i in 0 to N-1 generate
mode_choice:if MODE=0 generate
lane:entity work.copy_lane port map(Clock,Reset,Enable(i),Data(8*i+7 downto 8*i),Output(8*i+7 downto 8*i));
elsif MODE=1 generate
lane:entity work.invert_lane port map(Clock,Reset,Enable(i),Data(8*i+7 downto 8*i),Output(8*i+7 downto 8*i));
else generate
assert false report "invalid MODE" severity failure;
end generate;
end generate;
inactive:for i in N to 3 generate Output(8*i+7 downto 8*i)<=(others=>'0');end generate;
end;
