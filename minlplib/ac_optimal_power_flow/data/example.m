function mpc = example
% Made up for this repo: 5 buses, 3 generators and 5 lines.

mpc.version = '2';

% Powers are in units of this number of megawatts.
mpc.baseMVA = 100;

% bus type Pd Qd Gs Bs area Vm Va baseKV zone Vmax Vmin
mpc.bus = [
	1	3	0	0	0	0	1	1	0	230	1	1.05	0.95;
	2	1	75	25	0	0	1	1	0	230	1	1.05	0.95;
	3	2	5	15	0	0	1	1	0	230	1	1.05	0.95;
	4	1	135	25	0	10	1	1	0	230	1	1.05	0.95;
	5	2	25	5	0	0	1	1	0	230	1	1.05	0.95;
];

% bus Pg Qg Qmax Qmin Vg mBase status Pmax Pmin
mpc.gen = [
	1	0	0	150	-100	1	100	1	240	0;
	3	0	0	150	-100	1	100	1	260	0;
	5	0	0	150	-100	1	100	1	220	0;
];

% fbus tbus r x b rateA rateB rateC ratio angle status angmin angmax
mpc.branch = [
	1	2	0.012	0.12	0.06	100	0	0	0.96	0	1	-360	360;
	2	3	0.022	0.13	0.02	90	0	0	0	0	1	-360	360;
	3	4	0.018	0.11	0.06	90	0	0	0	0	1	-360	360;
	4	5	0.022	0.13	0.02	90	0	0	0	0	1	-360	360;
	1	5	0.014	0.14	0.06	100	0	0	0	0	1	-360	360;
];

% 2 startup shutdown n c2 c1 c0
mpc.gencost = [
	2	0	0	3	0.06	9	200;
	2	0	0	3	0.05	27	100;
	2	0	0	3	0.02	38	100;
];
