library ieee;use ieee.std_logic_1164.all;
library teach_lib;use teach_lib.xor_types.all;
entity xor_generic is generic(WIDTH:positive:=8);port(x:in std_ulogic_vector(WIDTH-1 downto 0);y:out std_ulogic_vector(WIDTH-1 downto 0));end;
architecture rtl of xor_generic is begin y<=x xor ones(WIDTH);end;
