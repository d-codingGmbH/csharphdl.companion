-- EX-022: illustrative combinational IP, interface contract is 8 bits.
library ieee;
use ieee.std_logic_1164.all;

entity xor8_vhdl is
  port (x : in std_logic_vector(7 downto 0);
        y : out std_logic_vector(7 downto 0));
end entity;

architecture rtl of xor8_vhdl is
begin
  y <= x xor x"FF";
end architecture;
