library ieee;use ieee.std_logic_1164.all;
package xor_types is function ones(n:positive)return std_ulogic_vector;end;
package body xor_types is function ones(n:positive)return std_ulogic_vector is
variable result:std_ulogic_vector(n-1 downto 0):=(others=>'1');begin return result;end;end;
