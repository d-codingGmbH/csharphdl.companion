library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

package mask_pkg is
  function masked(x : std_logic_vector; bias : natural) return std_logic_vector;
end package;
package body mask_pkg is
  function masked(x : std_logic_vector; bias : natural) return std_logic_vector is
  begin
    return x xor std_logic_vector(to_unsigned(bias, x'length));
  end function;
end package body;
