function mpc = example_congested
% Made up for this repo: 5 buses, 3 generators and 7 lines.

mpc.version = '2';

% Powers are in units of this number of megawatts.
mpc.baseMVA = 100;

% bus type Pd Qd Gs Bs area Vm Va baseKV zone Vmax Vmin
mpc.bus = [
	1	3	0	0	0	0	1	1	0	230	1	1.05	0.95;
	2	1	80	25	0	0	1	1	0	230	1	1.05	0.95;
	3	2	50	15	0	0	1	1	0	230	1	1.05	0.95;
	4	1	80	40	0	10	1	1	0	230	1	1.05	0.95;
	5	2	50	20	0	0	1	1	0	230	1	1.05	0.95;
];

% bus Pg Qg Qmax Qmin Vg mBase status Pmax Pmin
mpc.gen = [
	1	0	0	150	-100	1	100	1	180	0;
	3	0	0	150	-100	1	100	1	190	0;
	5	0	0	150	-100	1	100	1	260	0;
];

% fbus tbus r x b rateA rateB rateC ratio angle status angmin angmax
mpc.branch = [
	1	2	0.005	0.05	0.04	100	0	0	0	0	1	-360	360;
	2	3	0.025	0.15	0.02	50	0	0	0	0	1	-360	360;
	3	4	0.013	0.08	0.06	70	0	0	0	0	1	-360	360;
	4	5	0.007	0.06	0.06	130	0	0	0	0	1	-360	360;
	1	5	0.011	0.09	0.02	110	0	0	0	0	1	-360	360;
	2	5	0.018	0.18	0.06	90	0	0	0.96	0	1	-360	360;
	3	5	0.007	0.07	0.04	60	0	0	0	0	1	-360	360;
];

% 2 startup shutdown n c2 c1 c0
mpc.gencost = [
	2	0	0	3	0.05	8	300;
	2	0	0	3	0.02	24	200;
	2	0	0	3	0.02	28	300;
];
