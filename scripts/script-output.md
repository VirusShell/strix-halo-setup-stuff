$ ./verify-fhs-paths.sh 

===== 1. Does /opt/bin/lemonade-router exist? =====

ls: cannot access '/opt/bin/lemonade-router': No such file or directory
(not found)

===== 2. Does /etc/profile.d/lemonade.sh exist? =====

ls: cannot access '/etc/profile.d/lemonade.sh': No such file or directory
(not found)

===== 3. Does /etc/lemonade/ exist? Contents? =====

/etc/lemonade/:
total 20
drwxr-xr-x   3 root root  4096 Apr 21 12:29 .
drwxr-xr-x 155 root root 12288 Apr 26 04:23 ..
drwxr-xr-x   2 root root  4096 Apr 23 17:20 conf.d

/etc/lemonade/conf.d:
total 12
drwxr-xr-x 2 root root 4096 Apr 23 17:20 .
drwxr-xr-x 3 root root 4096 Apr 21 12:29 ..
-rw-r--r-- 1 root root  160 Apr  8 15:09 zz-secrets.conf

===== 4. Does /var/log/lemonade/ exist? =====

ls: cannot access '/var/log/lemonade/': No such file or directory
(not found)

===== 5. Full tree under /var/lib/lemonade/.cache/ =====

[sudo: authenticate] Password:                  
  3285122      4 drwxr-xr-x   7 lemonade lemonade     4096 Apr 26 04:00 /var/lib/lemonade/.cache/
  4096729      4 drwx------  67 lemonade lemonade     4096 Apr 26 04:00 /var/lib/lemonade/.cache/mesa_shader_cache
  4740832      4 drwx------   2 lemonade lemonade     4096 Apr 26 04:00 /var/lib/lemonade/.cache/mesa_shader_cache/34
  4740833      4 -rw-r--r--   1 lemonade lemonade      125 Apr 26 04:00 /var/lib/lemonade/.cache/mesa_shader_cache/34/abfcc6366d43db78b22eb7df9a63d46de12796edb34d784857e606b56c623d
  4740724      4 drwx------   2 lemonade lemonade     4096 Apr 26 04:00 /var/lib/lemonade/.cache/mesa_shader_cache/c5
  4740725      4 -rw-r--r--   1 lemonade lemonade      981 Apr 26 04:00 /var/lib/lemonade/.cache/mesa_shader_cache/c5/d2d5d626eadc626581f11154ab8ad2c15133ca61bedcacd918f67d568c241b
  4740708      4 drwx------   2 lemonade lemonade     4096 Apr 26 04:00 /var/lib/lemonade/.cache/mesa_shader_cache/f5
  4740709      4 -rw-r--r--   1 lemonade lemonade      366 Apr 26 04:00 /var/lib/lemonade/.cache/mesa_shader_cache/f5/b0543a6a63c0120c74c51a8f394c8a86433a27900a8d4f55dc24b0288fcddc
  4740773      4 drwx------   2 lemonade lemonade     4096 Apr 26 04:00 /var/lib/lemonade/.cache/mesa_shader_cache/96
  4740774      4 -rw-r--r--   1 lemonade lemonade      125 Apr 26 04:00 /var/lib/lemonade/.cache/mesa_shader_cache/96/419bc4102d275418b6756cc303bdae875c07ebc3da8e372659da09502aa37f
  4740814      4 drwx------   2 lemonade lemonade     4096 Apr 26 04:00 /var/lib/lemonade/.cache/mesa_shader_cache/bb
  4740815      4 -rw-r--r--   1 lemonade lemonade      125 Apr 26 04:00 /var/lib/lemonade/.cache/mesa_shader_cache/bb/2d0dc81d690b1d94756893884c17b0a9d516984e33941754a9934e830997a7
  4740760      4 drwx------   2 lemonade lemonade     4096 Apr 26 04:00 /var/lib/lemonade/.cache/mesa_shader_cache/fc
  4740761      4 -rw-r--r--   1 lemonade lemonade      125 Apr 26 04:00 /var/lib/lemonade/.cache/mesa_shader_cache/fc/0bcbfa0d0087dc87fd6c5667fb6cfaab3676c3486673f8af027a7669a9e869
  4740834      4 drwx------   2 lemonade lemonade     4096 Apr 26 04:00 /var/lib/lemonade/.cache/mesa_shader_cache/0a
  4740835      4 -rw-r--r--   1 lemonade lemonade     3202 Apr 26 04:00 /var/lib/lemonade/.cache/mesa_shader_cache/0a/22cd8ce7ad776f7834f7cb362a86d22c0ae34bfbf832b0e7395f44fc6ae2aa
  4740756      4 drwx------   2 lemonade lemonade     4096 Apr 26 04:00 /var/lib/lemonade/.cache/mesa_shader_cache/cc
  4740757      4 -rw-r--r--   1 lemonade lemonade      320 Apr 26 04:00 /var/lib/lemonade/.cache/mesa_shader_cache/cc/06a7618f813eb0d496262fed0b1e9d7ae65584bcce755a777190788831ba5b
  4740838      4 drwx------   2 lemonade lemonade     4096 Apr 26 04:00 /var/lib/lemonade/.cache/mesa_shader_cache/b1
  4740840      4 -rw-r--r--   1 lemonade lemonade     1452 Apr 26 04:00 /var/lib/lemonade/.cache/mesa_shader_cache/b1/29562873a8d843f6dfe3ec753b854c450c1cc460031dcdf27bee695ef94c3f
  4740740      4 drwx------   2 lemonade lemonade     4096 Apr 26 04:00 /var/lib/lemonade/.cache/mesa_shader_cache/ed
  4740741      4 -rw-r--r--   1 lemonade lemonade      325 Apr 26 04:00 /var/lib/lemonade/.cache/mesa_shader_cache/ed/6d33fce034f45e90e038eb643a22362ece8305aa418db2ae90bda844b4a3ac
  4740836      4 drwx------   2 lemonade lemonade     4096 Apr 26 04:00 /var/lib/lemonade/.cache/mesa_shader_cache/98
  4740837      4 -rw-r--r--   1 lemonade lemonade      125 Apr 26 04:00 /var/lib/lemonade/.cache/mesa_shader_cache/98/2d8e5d944183b4007c88440cb695ddaf8b6ce7705490fbc50408e96a0dee4a
  4740779      4 drwx------   2 lemonade lemonade     4096 Apr 26 04:00 /var/lib/lemonade/.cache/mesa_shader_cache/24
  4740781      4 -rw-r--r--   1 lemonade lemonade     1569 Apr 26 04:00 /var/lib/lemonade/.cache/mesa_shader_cache/24/33ad7afb1b6efef963df49c88d1e5923998cedd04daebddc7e0fde1b394032
  4740787      4 drwx------   2 lemonade lemonade     4096 Apr 26 04:00 /var/lib/lemonade/.cache/mesa_shader_cache/47
  4740789      4 -rw-r--r--   1 lemonade lemonade     1054 Apr 26 04:00 /var/lib/lemonade/.cache/mesa_shader_cache/47/ede51aee9378f51151711b1c689e3251bc845152d7eae9cf8c20042eadb535
  4096741   2052 -rw-r--r--   1 lemonade lemonade  2097160 Apr 26 04:00 /var/lib/lemonade/.cache/mesa_shader_cache/index
  4740732      4 drwx------   2 lemonade lemonade     4096 Apr 26 04:00 /var/lib/lemonade/.cache/mesa_shader_cache/78
  4740733      4 -rw-r--r--   1 lemonade lemonade      496 Apr 26 04:00 /var/lib/lemonade/.cache/mesa_shader_cache/78/ec233dacfbc649ebe98f3e0bb4f982a82e22f3894d39b4eaeabb9d323ca68d
  4740762      4 drwx------   2 lemonade lemonade     4096 Apr 26 04:00 /var/lib/lemonade/.cache/mesa_shader_cache/8b
  4740763      4 -rw-r--r--   1 lemonade lemonade     1875 Apr 26 04:00 /var/lib/lemonade/.cache/mesa_shader_cache/8b/88796cb26fb44ffbcf441bda633567f2028d553f8e8af33fbb191fb8f5cf77
  4096740      0 -rw-r--r--   1 lemonade lemonade        0 Apr 26 04:00 /var/lib/lemonade/.cache/mesa_shader_cache/marker
  4740753      4 drwx------   2 lemonade lemonade     4096 Apr 26 04:00 /var/lib/lemonade/.cache/mesa_shader_cache/52
  4740755      4 -rw-r--r--   1 lemonade lemonade      340 Apr 26 04:00 /var/lib/lemonade/.cache/mesa_shader_cache/52/5cd1a9c480a2ea06ee1431e49de1d9abb95a8463313146739bf41064044561
  4740728      4 drwx------   2 lemonade lemonade     4096 Apr 26 04:00 /var/lib/lemonade/.cache/mesa_shader_cache/1a
  4740730      4 -rw-r--r--   1 lemonade lemonade      612 Apr 26 04:00 /var/lib/lemonade/.cache/mesa_shader_cache/1a/20a70c4615f107687ba7b7d780905b5986ffea53252fe888174fdd88e7ed67
  4740808      4 drwx------   2 lemonade lemonade     4096 Apr 26 04:00 /var/lib/lemonade/.cache/mesa_shader_cache/6b
  4740810      4 -rw-r--r--   1 lemonade lemonade     1067 Apr 26 04:00 /var/lib/lemonade/.cache/mesa_shader_cache/6b/fece93887347f39bfdc5431e1b63c1cade6a79d263a4c2c1c36dcf29618e8c
  4740775      4 drwx------   2 lemonade lemonade     4096 Apr 26 04:00 /var/lib/lemonade/.cache/mesa_shader_cache/bd
  4740777      4 -rw-r--r--   1 lemonade lemonade     1135 Apr 26 04:00 /var/lib/lemonade/.cache/mesa_shader_cache/bd/d3a825f5667ff18d303713fa0a4816afc68e0456f462de8926894d225ce319
  4740713      4 drwx------   2 lemonade lemonade     4096 Apr 26 04:00 /var/lib/lemonade/.cache/mesa_shader_cache/0c
  4740715      4 -rw-r--r--   1 lemonade lemonade      125 Apr 26 04:00 /var/lib/lemonade/.cache/mesa_shader_cache/0c/4b745ae737ce29d0852cfea6bcdd7716e611490db545599a95b7403c4f98bb
  4740766      4 drwx------   2 lemonade lemonade     4096 Apr 26 04:00 /var/lib/lemonade/.cache/mesa_shader_cache/0b
  4740767      4 -rw-r--r--   1 lemonade lemonade      125 Apr 26 04:00 /var/lib/lemonade/.cache/mesa_shader_cache/0b/35b2ec336a6aa4d94a8131a787ff76928295095313d4aa0e16112249b65f86
  4740795      4 drwx------   2 lemonade lemonade     4096 Apr 26 04:00 /var/lib/lemonade/.cache/mesa_shader_cache/cf
  4740796      4 -rw-r--r--   1 lemonade lemonade      125 Apr 26 04:00 /var/lib/lemonade/.cache/mesa_shader_cache/cf/e1c3514f8eea94961d31c9109627b564e2718ac5c268c5b4f25293f23749f4
  4740770      4 drwx------   2 lemonade lemonade     4096 Apr 26 04:00 /var/lib/lemonade/.cache/mesa_shader_cache/a5
  4740771      4 -rw-r--r--   1 lemonade lemonade      463 Apr 26 04:00 /var/lib/lemonade/.cache/mesa_shader_cache/a5/6404115723397562f849443722654ecb93379244d0845064c781c8186fb44a
  4740720      4 drwx------   2 lemonade lemonade     4096 Apr 26 04:00 /var/lib/lemonade/.cache/mesa_shader_cache/08
  4740721      4 -rw-r--r--   1 lemonade lemonade     3616 Apr 26 04:00 /var/lib/lemonade/.cache/mesa_shader_cache/08/741ec7aa9c3c4e19ba6a5af0d560977cbe4fb59cb914bcf2195b829cf9dd03
  4740798      4 drwx------   2 lemonade lemonade     4096 Apr 26 04:00 /var/lib/lemonade/.cache/mesa_shader_cache/4f
  4740800      4 -rw-r--r--   1 lemonade lemonade      125 Apr 26 04:00 /var/lib/lemonade/.cache/mesa_shader_cache/4f/69a70f836b5bef35393070b24cd156faae8a05337a61b39ef046e0ea776ea9
  4740801      4 -rw-r--r--   1 lemonade lemonade      125 Apr 26 04:00 /var/lib/lemonade/.cache/mesa_shader_cache/4f/c63317d2427a41c98ca2f5454a36a60423320169a56b6b3d9d99be17c77d11
  4740729      4 drwx------   2 lemonade lemonade     4096 Apr 26 04:00 /var/lib/lemonade/.cache/mesa_shader_cache/f7
  4740731      4 -rw-r--r--   1 lemonade lemonade      125 Apr 26 04:00 /var/lib/lemonade/.cache/mesa_shader_cache/f7/e6e2115e26e9f2628f7c8af1f086a270f3c0c620de0432a0bce0e9649799c6
  4740712      4 drwx------   2 lemonade lemonade     4096 Apr 26 04:00 /var/lib/lemonade/.cache/mesa_shader_cache/2d
  4740839      4 -rw-r--r--   1 lemonade lemonade      125 Apr 26 04:00 /var/lib/lemonade/.cache/mesa_shader_cache/2d/882848a050bab7a3c08accb782e8583bbb5011248457399dcd23fbad1e66e8
  4740714      4 -rw-r--r--   1 lemonade lemonade      594 Apr 26 04:00 /var/lib/lemonade/.cache/mesa_shader_cache/2d/c258a2d87fe79d2b2f3ba88933d78673f6d02ba3ea94f11e695844e7337c19
  4740806      4 drwx------   2 lemonade lemonade     4096 Apr 26 04:00 /var/lib/lemonade/.cache/mesa_shader_cache/e7
  4740807      4 -rw-r--r--   1 lemonade lemonade      125 Apr 26 04:00 /var/lib/lemonade/.cache/mesa_shader_cache/e7/cc8e3155b376b8c80d15c4c5719161b91d7ed70ca37fa931e9024f9e8dddf5
  4740737      4 drwx------   2 lemonade lemonade     4096 Apr 26 04:00 /var/lib/lemonade/.cache/mesa_shader_cache/77
  4740739      4 -rw-r--r--   1 lemonade lemonade      125 Apr 26 04:00 /var/lib/lemonade/.cache/mesa_shader_cache/77/3cc08ffbbdea683207c15a47f16de9b4fa4b56ec08e05dcb41c57d7f4f296e
  4740722      4 drwx------   2 lemonade lemonade     4096 Apr 26 04:00 /var/lib/lemonade/.cache/mesa_shader_cache/18
  4740723      4 -rw-r--r--   1 lemonade lemonade      125 Apr 26 04:00 /var/lib/lemonade/.cache/mesa_shader_cache/18/1612d3ca435e13b55140adbc364ee53e93292a62aa60011ce155a254a5099c
  4740783      4 drwx------   2 lemonade lemonade     4096 Apr 26 04:00 /var/lib/lemonade/.cache/mesa_shader_cache/4c
  4740784      8 -rw-r--r--   1 lemonade lemonade     4194 Apr 26 04:00 /var/lib/lemonade/.cache/mesa_shader_cache/4c/47af79a65dff8d2e6c860705799b60636b883775e3b5eb16a87da32931101e
  4740804      4 drwx------   2 lemonade lemonade     4096 Apr 26 04:00 /var/lib/lemonade/.cache/mesa_shader_cache/16
  4740805      4 -rw-r--r--   1 lemonade lemonade     1348 Apr 26 04:00 /var/lib/lemonade/.cache/mesa_shader_cache/16/5ab02f36dfbc1a56bbde96ab235cf59ec9afe0cd77aca4bc41f5c73addbe36
  4740718      4 drwx------   2 lemonade lemonade     4096 Apr 26 04:00 /var/lib/lemonade/.cache/mesa_shader_cache/76
  4740772      4 -rw-r--r--   1 lemonade lemonade     1132 Apr 26 04:00 /var/lib/lemonade/.cache/mesa_shader_cache/76/9355e0b74b310f9d59eb3c6e7f353a634a15a8439942ca7a7035e72bbab2eb
  4740719      4 -rw-r--r--   1 lemonade lemonade      125 Apr 26 04:00 /var/lib/lemonade/.cache/mesa_shader_cache/76/358ff942d1f8b53fa550b0cce4eb0cbd98eec4633e66d5aab0fa76fd8359f4
  4740797      4 drwx------   2 lemonade lemonade     4096 Apr 26 04:00 /var/lib/lemonade/.cache/mesa_shader_cache/e6
  4740799      4 -rw-r--r--   1 lemonade lemonade     1135 Apr 26 04:00 /var/lib/lemonade/.cache/mesa_shader_cache/e6/ddc8d2ad760a22a2ab16d2f26798aabf3cbac21e81868fad26a6e22db4d6c3
  4740749      4 drwx------   2 lemonade lemonade     4096 Apr 26 04:00 /var/lib/lemonade/.cache/mesa_shader_cache/36
  4740751      4 -rw-r--r--   1 lemonade lemonade      125 Apr 26 04:00 /var/lib/lemonade/.cache/mesa_shader_cache/36/6c3abdb2d55a3feb6460d6701186322774cdac0fc4f29eec1717c2e49a06c6
  4740704      4 drwx------   2 lemonade lemonade     4096 Apr 26 04:00 /var/lib/lemonade/.cache/mesa_shader_cache/c3
  4740706      8 -rw-r--r--   1 lemonade lemonade     6860 Apr 26 04:00 /var/lib/lemonade/.cache/mesa_shader_cache/c3/3516d96318f44c822001183a22ef01d9e840aadb45d126a3adbbd4929c2b6e
  4740785      4 drwx------   2 lemonade lemonade     4096 Apr 26 04:00 /var/lib/lemonade/.cache/mesa_shader_cache/ab
  4740786      4 -rw-r--r--   1 lemonade lemonade      125 Apr 26 04:00 /var/lib/lemonade/.cache/mesa_shader_cache/ab/59a959d3ed09ca5298047ef5306b23fe891e32fe84ebfd33165f82cd0903da
  4740821      4 drwx------   2 lemonade lemonade     4096 Apr 26 04:00 /var/lib/lemonade/.cache/mesa_shader_cache/4e
  4740822      4 -rw-r--r--   1 lemonade lemonade     1062 Apr 26 04:00 /var/lib/lemonade/.cache/mesa_shader_cache/4e/eef629ef1d8625695dbcd64dddb2f39867e414a1ef4b5a4d84904dc27a89a5
  4740748      4 drwx------   2 lemonade lemonade     4096 Apr 26 04:00 /var/lib/lemonade/.cache/mesa_shader_cache/fd
  4740750      4 -rw-r--r--   1 lemonade lemonade      770 Apr 26 04:00 /var/lib/lemonade/.cache/mesa_shader_cache/fd/685b3645de8819c970660aed2c3c4e2417eec1af73a1b0fe9f64be53414aaf
  4740745      4 drwx------   2 lemonade lemonade     4096 Apr 26 04:00 /var/lib/lemonade/.cache/mesa_shader_cache/2f
  4740747      4 -rw-r--r--   1 lemonade lemonade      125 Apr 26 04:00 /var/lib/lemonade/.cache/mesa_shader_cache/2f/65a897b62ee2793ed535bbce905ed5dd7f2f6300e18bec027399accd041171
  4740823      4 drwx------   2 lemonade lemonade     4096 Apr 26 04:00 /var/lib/lemonade/.cache/mesa_shader_cache/5e
  4740825      4 -rw-r--r--   1 lemonade lemonade      125 Apr 26 04:00 /var/lib/lemonade/.cache/mesa_shader_cache/5e/8780074f3e0d09e582782683506e1af2e146cecdc903da828cd4370a0ef107
  4740790      4 drwx------   2 lemonade lemonade     4096 Apr 26 04:00 /var/lib/lemonade/.cache/mesa_shader_cache/2a
  4740792      8 -rw-r--r--   1 lemonade lemonade     4681 Apr 26 04:00 /var/lib/lemonade/.cache/mesa_shader_cache/2a/39ea1c7d86e6732b658d49661c344d6d9beef7557288de530bbc42d6890cd0
  4740705      4 drwx------   2 lemonade lemonade     4096 Apr 26 04:00 /var/lib/lemonade/.cache/mesa_shader_cache/be
  4740707      4 -rw-r--r--   1 lemonade lemonade      125 Apr 26 04:00 /var/lib/lemonade/.cache/mesa_shader_cache/be/5ea9f42d003f2108c5d379e0c9dffa369774a074d22fad8142ff06a1e54540
  4740764      4 drwx------   2 lemonade lemonade     4096 Apr 26 04:00 /var/lib/lemonade/.cache/mesa_shader_cache/a3
  4740765      4 -rw-r--r--   1 lemonade lemonade     1458 Apr 26 04:00 /var/lib/lemonade/.cache/mesa_shader_cache/a3/af240d07753b5e4465fbc901d5ef7d8c563fa844eb792cf64b9e915e641994
  4740716      4 drwx------   2 lemonade lemonade     4096 Apr 26 04:00 /var/lib/lemonade/.cache/mesa_shader_cache/56
  4740717      4 -rw-r--r--   1 lemonade lemonade      668 Apr 26 04:00 /var/lib/lemonade/.cache/mesa_shader_cache/56/7ffc8b863f68b76839fafcc251dc8b9f0cf114eb14da187f96b9ef270987cb
  4740752      4 drwx------   2 lemonade lemonade     4096 Apr 26 04:00 /var/lib/lemonade/.cache/mesa_shader_cache/1b
  4740754      4 -rw-r--r--   1 lemonade lemonade      125 Apr 26 04:00 /var/lib/lemonade/.cache/mesa_shader_cache/1b/a8c4f1b7ecf149b680f8fc56107a5a2446f660bb374fb3efd150f7a337c9fc
  4740736      4 drwx------   2 lemonade lemonade     4096 Apr 26 04:00 /var/lib/lemonade/.cache/mesa_shader_cache/9e
  4740738      4 -rw-r--r--   1 lemonade lemonade     2332 Apr 26 04:00 /var/lib/lemonade/.cache/mesa_shader_cache/9e/e4578d27a0357b011632a81baa0bedc1e4130c642d235a8a8778e6cdd8c732
  4740788      4 -rw-r--r--   1 lemonade lemonade      125 Apr 26 04:00 /var/lib/lemonade/.cache/mesa_shader_cache/9e/3f7416e858366a19867405656502d5b1d6c1119a2832269d0b8707299a1d17
  4740742      4 drwx------   2 lemonade lemonade     4096 Apr 26 04:00 /var/lib/lemonade/.cache/mesa_shader_cache/06
  4740743      4 -rw-r--r--   1 lemonade lemonade      125 Apr 26 04:00 /var/lib/lemonade/.cache/mesa_shader_cache/06/62385ae5a5b84815f0c705aa201353c422a8b64484390475596516d105a601
  4740819      4 drwx------   2 lemonade lemonade     4096 Apr 26 04:00 /var/lib/lemonade/.cache/mesa_shader_cache/3a
  4740820      4 -rw-r--r--   1 lemonade lemonade      125 Apr 26 04:00 /var/lib/lemonade/.cache/mesa_shader_cache/3a/516f5fb40f65c81f80136491a3c711b77841c7b73359cbc93df7c6dc541a35
  4740768      4 drwx------   2 lemonade lemonade     4096 Apr 26 04:00 /var/lib/lemonade/.cache/mesa_shader_cache/eb
  4740769      4 -rw-r--r--   1 lemonade lemonade      125 Apr 26 04:00 /var/lib/lemonade/.cache/mesa_shader_cache/eb/0a6126072eadc1ea8ddbc38295f35234c644a84fa67de9503493f7dc661348
  4740726      4 drwx------   2 lemonade lemonade     4096 Apr 26 04:00 /var/lib/lemonade/.cache/mesa_shader_cache/f1
  4740727      4 -rw-r--r--   1 lemonade lemonade      125 Apr 26 04:00 /var/lib/lemonade/.cache/mesa_shader_cache/f1/0675780435929f85ce583cf5052f1b27a19fe99b59a3d638f7e8acce76c999
  4740824      4 drwx------   2 lemonade lemonade     4096 Apr 26 04:00 /var/lib/lemonade/.cache/mesa_shader_cache/a9
  4740826      4 -rw-r--r--   1 lemonade lemonade     1345 Apr 26 04:00 /var/lib/lemonade/.cache/mesa_shader_cache/a9/e8ee8ea73e7577856669c9215b7039c1d20a0f029eeab200ca424917806dd5
  4740710      4 drwx------   2 lemonade lemonade     4096 Apr 26 04:00 /var/lib/lemonade/.cache/mesa_shader_cache/59
  4740711      4 -rw-r--r--   1 lemonade lemonade      125 Apr 26 04:00 /var/lib/lemonade/.cache/mesa_shader_cache/59/85d285db5c89bd18645d54efc88231a25e78d532abe122e7a9657a828fd6f2
  4740758      4 drwx------   2 lemonade lemonade     4096 Apr 26 04:00 /var/lib/lemonade/.cache/mesa_shader_cache/02
  4740759      4 -rw-r--r--   1 lemonade lemonade      125 Apr 26 04:00 /var/lib/lemonade/.cache/mesa_shader_cache/02/6f524e4fcb52dfbc3a3620d6229af865714c11967dbe77fc51342d36546ce7
  4740776      4 drwx------   2 lemonade lemonade     4096 Apr 26 04:00 /var/lib/lemonade/.cache/mesa_shader_cache/51
  4740778      4 -rw-r--r--   1 lemonade lemonade      125 Apr 26 04:00 /var/lib/lemonade/.cache/mesa_shader_cache/51/0745ecaf0d7438cb73b16a42d5b91bbfdd772a677db6b032859a29c0a175ba
  4740744      4 drwx------   2 lemonade lemonade     4096 Apr 26 04:00 /var/lib/lemonade/.cache/mesa_shader_cache/e2
  4740791      4 -rw-r--r--   1 lemonade lemonade      125 Apr 26 04:00 /var/lib/lemonade/.cache/mesa_shader_cache/e2/34b28c07eb76341d1502c032da1a555b05930d4ce257a3743f993baf6e9ed3
  4740746      4 -rw-r--r--   1 lemonade lemonade     1824 Apr 26 04:00 /var/lib/lemonade/.cache/mesa_shader_cache/e2/0bc38c51f5d96aeb66aac69a761e7b36a896d3e3a2dcb98d6c28c54918ed43
  4740816      4 drwx------   2 lemonade lemonade     4096 Apr 26 04:00 /var/lib/lemonade/.cache/mesa_shader_cache/9d
  4740818     12 -rw-r--r--   1 lemonade lemonade     9455 Apr 26 04:00 /var/lib/lemonade/.cache/mesa_shader_cache/9d/fe6c4adb483708d33770e99056db0df87509cfec6f822778d2a6f9d4358e76
  4740802      4 drwx------   2 lemonade lemonade     4096 Apr 26 04:00 /var/lib/lemonade/.cache/mesa_shader_cache/49
  4740803      8 -rw-r--r--   1 lemonade lemonade     4390 Apr 26 04:00 /var/lib/lemonade/.cache/mesa_shader_cache/49/12e534de1d7941866c00345efa73ae8ae4290b111e263d6a77c517572c5969
  4740734      4 drwx------   2 lemonade lemonade     4096 Apr 26 04:00 /var/lib/lemonade/.cache/mesa_shader_cache/33
  4740735      4 -rw-r--r--   1 lemonade lemonade      125 Apr 26 04:00 /var/lib/lemonade/.cache/mesa_shader_cache/33/ef4254d6b0ff268f92b153304dc0427ca6a5ea4a4e713f51f043dbc66489fb
  4740809      4 drwx------   2 lemonade lemonade     4096 Apr 26 04:00 /var/lib/lemonade/.cache/mesa_shader_cache/22
  4740811      4 -rw-r--r--   1 lemonade lemonade      125 Apr 26 04:00 /var/lib/lemonade/.cache/mesa_shader_cache/22/005cae196ea8cf1b8e5e1c848d06862df2e7719d98248d959ae9cb51fe6058
  4740793      4 drwx------   2 lemonade lemonade     4096 Apr 26 04:00 /var/lib/lemonade/.cache/mesa_shader_cache/10
  4740794      4 -rw-r--r--   1 lemonade lemonade     1261 Apr 26 04:00 /var/lib/lemonade/.cache/mesa_shader_cache/10/c5b6cd8b43478799fdfa55bb96b340ac2289031c2642122373d08c3e00e323
  4740829      4 drwx------   2 lemonade lemonade     4096 Apr 26 04:00 /var/lib/lemonade/.cache/mesa_shader_cache/f6
  4740830      4 -rw-r--r--   1 lemonade lemonade      125 Apr 26 04:00 /var/lib/lemonade/.cache/mesa_shader_cache/f6/a2d0c1fc836575561f603b13f45ed91587b37bace878abc32f6f8c9f808d38
  4740812      4 drwx------   2 lemonade lemonade     4096 Apr 26 04:00 /var/lib/lemonade/.cache/mesa_shader_cache/ac
  4740817      4 -rw-r--r--   1 lemonade lemonade      125 Apr 26 04:00 /var/lib/lemonade/.cache/mesa_shader_cache/ac/85616acafea390470b6111830ad7f3c760548ed19b2d884e9185ae1eff8d08
  4740813      4 -rw-r--r--   1 lemonade lemonade      506 Apr 26 04:00 /var/lib/lemonade/.cache/mesa_shader_cache/ac/6553662a61352989089be0133e21820489637e6437e24e449d7861b742e9c6
  4740780      4 drwx------   2 lemonade lemonade     4096 Apr 26 04:00 /var/lib/lemonade/.cache/mesa_shader_cache/3f
  4740782      4 -rw-r--r--   1 lemonade lemonade      125 Apr 26 04:00 /var/lib/lemonade/.cache/mesa_shader_cache/3f/04672ef1a5fd9ed2bcb9756a185daf4105d21ad0b19fbd0a914d389e944f6f
  4740827      4 drwx------   2 lemonade lemonade     4096 Apr 26 04:00 /var/lib/lemonade/.cache/mesa_shader_cache/91
  4740831      4 -rw-r--r--   1 lemonade lemonade     1833 Apr 26 04:00 /var/lib/lemonade/.cache/mesa_shader_cache/91/86cb28467b9924ac99e773412e3ff8ead0cbcd82514d9ace19016f9c3069a3
  4740828      4 -rw-r--r--   1 lemonade lemonade      930 Apr 26 04:00 /var/lib/lemonade/.cache/mesa_shader_cache/91/5f9d8c7c78a47e13b8bbbaea7088be426f02898a5b0cbedea242fc8749df71
  4096742      4 drwx------  52 lemonade lemonade     4096 Apr 26 04:00 /var/lib/lemonade/.cache/radv_builtin_shaders
  4358909      4 drwxr-xr-x   2 lemonade lemonade     4096 Apr 26 04:00 /var/lib/lemonade/.cache/radv_builtin_shaders/part38
  4358910      4 -rw-r--r--   1 lemonade lemonade       20 Apr 26 04:00 /var/lib/lemonade/.cache/radv_builtin_shaders/part38/mesa_cache.db
  4358911      4 -rw-r--r--   1 lemonade lemonade       20 Apr 26 04:00 /var/lib/lemonade/.cache/radv_builtin_shaders/part38/mesa_cache.idx
  4358903      4 drwxr-xr-x   2 lemonade lemonade     4096 Apr 26 04:00 /var/lib/lemonade/.cache/radv_builtin_shaders/part36
  4358904      4 -rw-r--r--   1 lemonade lemonade       20 Apr 26 04:00 /var/lib/lemonade/.cache/radv_builtin_shaders/part36/mesa_cache.db
  4358905      4 -rw-r--r--   1 lemonade lemonade       20 Apr 26 04:00 /var/lib/lemonade/.cache/radv_builtin_shaders/part36/mesa_cache.idx
  4096763      4 drwxr-xr-x   2 lemonade lemonade     4096 Apr 26 04:00 /var/lib/lemonade/.cache/radv_builtin_shaders/part6
  4096764      4 -rw-r--r--   1 lemonade lemonade       20 Apr 26 04:00 /var/lib/lemonade/.cache/radv_builtin_shaders/part6/mesa_cache.db
  4096765      4 -rw-r--r--   1 lemonade lemonade       20 Apr 26 04:00 /var/lib/lemonade/.cache/radv_builtin_shaders/part6/mesa_cache.idx
  4740701      4 drwxr-xr-x   2 lemonade lemonade     4096 Apr 26 04:00 /var/lib/lemonade/.cache/radv_builtin_shaders/part49
  4740702      4 -rw-r--r--   1 lemonade lemonade       20 Apr 26 04:00 /var/lib/lemonade/.cache/radv_builtin_shaders/part49/mesa_cache.db
  4740703      4 -rw-r--r--   1 lemonade lemonade       20 Apr 26 04:00 /var/lib/lemonade/.cache/radv_builtin_shaders/part49/mesa_cache.idx
  4227821      4 drwxr-xr-x   2 lemonade lemonade     4096 Apr 26 04:00 /var/lib/lemonade/.cache/radv_builtin_shaders/part17
  4227822      4 -rw-r--r--   1 lemonade lemonade       20 Apr 26 04:00 /var/lib/lemonade/.cache/radv_builtin_shaders/part17/mesa_cache.db
  4227823      4 -rw-r--r--   1 lemonade lemonade       20 Apr 26 04:00 /var/lib/lemonade/.cache/radv_builtin_shaders/part17/mesa_cache.idx
  4358876      4 drwxr-xr-x   2 lemonade lemonade     4096 Apr 26 04:00 /var/lib/lemonade/.cache/radv_builtin_shaders/part27
  4358877      4 -rw-r--r--   1 lemonade lemonade       20 Apr 26 04:00 /var/lib/lemonade/.cache/radv_builtin_shaders/part27/mesa_cache.db
  4358878      4 -rw-r--r--   1 lemonade lemonade       20 Apr 26 04:00 /var/lib/lemonade/.cache/radv_builtin_shaders/part27/mesa_cache.idx
  4096766      4 drwxr-xr-x   2 lemonade lemonade     4096 Apr 26 04:00 /var/lib/lemonade/.cache/radv_builtin_shaders/part7
  4096767      4 -rw-r--r--   1 lemonade lemonade       20 Apr 26 04:00 /var/lib/lemonade/.cache/radv_builtin_shaders/part7/mesa_cache.db
  4096768      4 -rw-r--r--   1 lemonade lemonade       20 Apr 26 04:00 /var/lib/lemonade/.cache/radv_builtin_shaders/part7/mesa_cache.idx
  4227833      4 drwxr-xr-x   2 lemonade lemonade     4096 Apr 26 04:00 /var/lib/lemonade/.cache/radv_builtin_shaders/part21
  4227834      4 -rw-r--r--   1 lemonade lemonade       20 Apr 26 04:00 /var/lib/lemonade/.cache/radv_builtin_shaders/part21/mesa_cache.db
  4227835      4 -rw-r--r--   1 lemonade lemonade       20 Apr 26 04:00 /var/lib/lemonade/.cache/radv_builtin_shaders/part21/mesa_cache.idx
  4096775      4 drwxr-xr-x   2 lemonade lemonade     4096 Apr 26 04:00 /var/lib/lemonade/.cache/radv_builtin_shaders/part10
  4096776      4 -rw-r--r--   1 lemonade lemonade       20 Apr 26 04:00 /var/lib/lemonade/.cache/radv_builtin_shaders/part10/mesa_cache.db
  4096777      4 -rw-r--r--   1 lemonade lemonade       20 Apr 26 04:00 /var/lib/lemonade/.cache/radv_builtin_shaders/part10/mesa_cache.idx
  4096772      4 drwxr-xr-x   2 lemonade lemonade     4096 Apr 26 04:00 /var/lib/lemonade/.cache/radv_builtin_shaders/part9
  4096773      4 -rw-r--r--   1 lemonade lemonade       20 Apr 26 04:00 /var/lib/lemonade/.cache/radv_builtin_shaders/part9/mesa_cache.db
  4096774      4 -rw-r--r--   1 lemonade lemonade       20 Apr 26 04:00 /var/lib/lemonade/.cache/radv_builtin_shaders/part9/mesa_cache.idx
  4227806      4 drwxr-xr-x   2 lemonade lemonade     4096 Apr 26 04:00 /var/lib/lemonade/.cache/radv_builtin_shaders/part12
  4227807      4 -rw-r--r--   1 lemonade lemonade       20 Apr 26 04:00 /var/lib/lemonade/.cache/radv_builtin_shaders/part12/mesa_cache.db
  4227808      4 -rw-r--r--   1 lemonade lemonade       20 Apr 26 04:00 /var/lib/lemonade/.cache/radv_builtin_shaders/part12/mesa_cache.idx
  4358882      4 drwxr-xr-x   2 lemonade lemonade     4096 Apr 26 04:00 /var/lib/lemonade/.cache/radv_builtin_shaders/part29
  4358883      4 -rw-r--r--   1 lemonade lemonade       20 Apr 26 04:00 /var/lib/lemonade/.cache/radv_builtin_shaders/part29/mesa_cache.db
  4358884      4 -rw-r--r--   1 lemonade lemonade       20 Apr 26 04:00 /var/lib/lemonade/.cache/radv_builtin_shaders/part29/mesa_cache.idx
  4096744   2052 -rw-r--r--   1 lemonade lemonade  2097160 Apr 26 04:00 /var/lib/lemonade/.cache/radv_builtin_shaders/index
  4227839      4 drwxr-xr-x   2 lemonade lemonade     4096 Apr 26 04:00 /var/lib/lemonade/.cache/radv_builtin_shaders/part23
  4227840      4 -rw-r--r--   1 lemonade lemonade       20 Apr 26 04:00 /var/lib/lemonade/.cache/radv_builtin_shaders/part23/mesa_cache.db
  4227841      4 -rw-r--r--   1 lemonade lemonade       20 Apr 26 04:00 /var/lib/lemonade/.cache/radv_builtin_shaders/part23/mesa_cache.idx
  4227842      4 drwxr-xr-x   2 lemonade lemonade     4096 Apr 26 04:00 /var/lib/lemonade/.cache/radv_builtin_shaders/part24
  4227843      4 -rw-r--r--   1 lemonade lemonade       20 Apr 26 04:00 /var/lib/lemonade/.cache/radv_builtin_shaders/part24/mesa_cache.db
  4227844      4 -rw-r--r--   1 lemonade lemonade       20 Apr 26 04:00 /var/lib/lemonade/.cache/radv_builtin_shaders/part24/mesa_cache.idx
  4096769      4 drwxr-xr-x   2 lemonade lemonade     4096 Apr 26 04:00 /var/lib/lemonade/.cache/radv_builtin_shaders/part8
  4096770      4 -rw-r--r--   1 lemonade lemonade       20 Apr 26 04:00 /var/lib/lemonade/.cache/radv_builtin_shaders/part8/mesa_cache.db
  4096771      4 -rw-r--r--   1 lemonade lemonade       20 Apr 26 04:00 /var/lib/lemonade/.cache/radv_builtin_shaders/part8/mesa_cache.idx
  4358888      4 drwxr-xr-x   2 lemonade lemonade     4096 Apr 26 04:00 /var/lib/lemonade/.cache/radv_builtin_shaders/part31
  4358889      4 -rw-r--r--   1 lemonade lemonade       20 Apr 26 04:00 /var/lib/lemonade/.cache/radv_builtin_shaders/part31/mesa_cache.db
  4358890      4 -rw-r--r--   1 lemonade lemonade       20 Apr 26 04:00 /var/lib/lemonade/.cache/radv_builtin_shaders/part31/mesa_cache.idx
  4096743      0 -rw-r--r--   1 lemonade lemonade        0 Apr 26 04:00 /var/lib/lemonade/.cache/radv_builtin_shaders/marker
  4096751      4 drwxr-xr-x   2 lemonade lemonade     4096 Apr 26 04:00 /var/lib/lemonade/.cache/radv_builtin_shaders/part2
  4096752      4 -rw-r--r--   1 lemonade lemonade       20 Apr 26 04:00 /var/lib/lemonade/.cache/radv_builtin_shaders/part2/mesa_cache.db
  4096753      4 -rw-r--r--   1 lemonade lemonade       20 Apr 26 04:00 /var/lib/lemonade/.cache/radv_builtin_shaders/part2/mesa_cache.idx
  4358873      4 drwxr-xr-x   2 lemonade lemonade     4096 Apr 26 04:00 /var/lib/lemonade/.cache/radv_builtin_shaders/part26
  4358874      4 -rw-r--r--   1 lemonade lemonade       20 Apr 26 04:00 /var/lib/lemonade/.cache/radv_builtin_shaders/part26/mesa_cache.db
  4358875      4 -rw-r--r--   1 lemonade lemonade       20 Apr 26 04:00 /var/lib/lemonade/.cache/radv_builtin_shaders/part26/mesa_cache.idx
  4358897      4 drwxr-xr-x   2 lemonade lemonade     4096 Apr 26 04:00 /var/lib/lemonade/.cache/radv_builtin_shaders/part34
  4358898      4 -rw-r--r--   1 lemonade lemonade       20 Apr 26 04:00 /var/lib/lemonade/.cache/radv_builtin_shaders/part34/mesa_cache.db
  4358899      4 -rw-r--r--   1 lemonade lemonade       20 Apr 26 04:00 /var/lib/lemonade/.cache/radv_builtin_shaders/part34/mesa_cache.idx
  4227818      4 drwxr-xr-x   2 lemonade lemonade     4096 Apr 26 04:00 /var/lib/lemonade/.cache/radv_builtin_shaders/part16
  4227819      4 -rw-r--r--   1 lemonade lemonade       20 Apr 26 04:00 /var/lib/lemonade/.cache/radv_builtin_shaders/part16/mesa_cache.db
  4227820      4 -rw-r--r--   1 lemonade lemonade       20 Apr 26 04:00 /var/lib/lemonade/.cache/radv_builtin_shaders/part16/mesa_cache.idx
  4227824      4 drwxr-xr-x   2 lemonade lemonade     4096 Apr 26 04:00 /var/lib/lemonade/.cache/radv_builtin_shaders/part18
  4227825      4 -rw-r--r--   1 lemonade lemonade       20 Apr 26 04:00 /var/lib/lemonade/.cache/radv_builtin_shaders/part18/mesa_cache.db
  4227826      4 -rw-r--r--   1 lemonade lemonade       20 Apr 26 04:00 /var/lib/lemonade/.cache/radv_builtin_shaders/part18/mesa_cache.idx
  4227836      4 drwxr-xr-x   2 lemonade lemonade     4096 Apr 26 04:00 /var/lib/lemonade/.cache/radv_builtin_shaders/part22
  4227837      4 -rw-r--r--   1 lemonade lemonade       20 Apr 26 04:00 /var/lib/lemonade/.cache/radv_builtin_shaders/part22/mesa_cache.db
  4227838      4 -rw-r--r--   1 lemonade lemonade       20 Apr 26 04:00 /var/lib/lemonade/.cache/radv_builtin_shaders/part22/mesa_cache.idx
  4740692      4 drwxr-xr-x   2 lemonade lemonade     4096 Apr 26 04:00 /var/lib/lemonade/.cache/radv_builtin_shaders/part46
  4740693      4 -rw-r--r--   1 lemonade lemonade       20 Apr 26 04:00 /var/lib/lemonade/.cache/radv_builtin_shaders/part46/mesa_cache.db
  4740694      4 -rw-r--r--   1 lemonade lemonade       20 Apr 26 04:00 /var/lib/lemonade/.cache/radv_builtin_shaders/part46/mesa_cache.idx
  4358906      4 drwxr-xr-x   2 lemonade lemonade     4096 Apr 26 04:00 /var/lib/lemonade/.cache/radv_builtin_shaders/part37
  4358907      4 -rw-r--r--   1 lemonade lemonade       20 Apr 26 04:00 /var/lib/lemonade/.cache/radv_builtin_shaders/part37/mesa_cache.db
  4358908      4 -rw-r--r--   1 lemonade lemonade       20 Apr 26 04:00 /var/lib/lemonade/.cache/radv_builtin_shaders/part37/mesa_cache.idx
  4227812      4 drwxr-xr-x   2 lemonade lemonade     4096 Apr 26 04:00 /var/lib/lemonade/.cache/radv_builtin_shaders/part14
  4227813      4 -rw-r--r--   1 lemonade lemonade       20 Apr 26 04:00 /var/lib/lemonade/.cache/radv_builtin_shaders/part14/mesa_cache.db
  4227814      4 -rw-r--r--   1 lemonade lemonade       20 Apr 26 04:00 /var/lib/lemonade/.cache/radv_builtin_shaders/part14/mesa_cache.idx
  4227845      4 drwxr-xr-x   2 lemonade lemonade     4096 Apr 26 04:00 /var/lib/lemonade/.cache/radv_builtin_shaders/part25
  4227846      4 -rw-r--r--   1 lemonade lemonade       20 Apr 26 04:00 /var/lib/lemonade/.cache/radv_builtin_shaders/part25/mesa_cache.db
  4227847      4 -rw-r--r--   1 lemonade lemonade       20 Apr 26 04:00 /var/lib/lemonade/.cache/radv_builtin_shaders/part25/mesa_cache.idx
  4740698      4 drwxr-xr-x   2 lemonade lemonade     4096 Apr 26 04:00 /var/lib/lemonade/.cache/radv_builtin_shaders/part48
  4740699      4 -rw-r--r--   1 lemonade lemonade       20 Apr 26 04:00 /var/lib/lemonade/.cache/radv_builtin_shaders/part48/mesa_cache.db
  4740700      4 -rw-r--r--   1 lemonade lemonade       20 Apr 26 04:00 /var/lib/lemonade/.cache/radv_builtin_shaders/part48/mesa_cache.idx
  4096748      4 drwxr-xr-x   2 lemonade lemonade     4096 Apr 26 04:00 /var/lib/lemonade/.cache/radv_builtin_shaders/part1
  4096749      4 -rw-r--r--   1 lemonade lemonade       20 Apr 26 04:00 /var/lib/lemonade/.cache/radv_builtin_shaders/part1/mesa_cache.db
  4096750      4 -rw-r--r--   1 lemonade lemonade       20 Apr 26 04:00 /var/lib/lemonade/.cache/radv_builtin_shaders/part1/mesa_cache.idx
  4227827      4 drwxr-xr-x   2 lemonade lemonade     4096 Apr 26 04:00 /var/lib/lemonade/.cache/radv_builtin_shaders/part19
  4227828      4 -rw-r--r--   1 lemonade lemonade       20 Apr 26 04:00 /var/lib/lemonade/.cache/radv_builtin_shaders/part19/mesa_cache.db
  4227829      4 -rw-r--r--   1 lemonade lemonade       20 Apr 26 04:00 /var/lib/lemonade/.cache/radv_builtin_shaders/part19/mesa_cache.idx
  4358885      4 drwxr-xr-x   2 lemonade lemonade     4096 Apr 26 04:00 /var/lib/lemonade/.cache/radv_builtin_shaders/part30
  4358886      4 -rw-r--r--   1 lemonade lemonade       20 Apr 26 04:00 /var/lib/lemonade/.cache/radv_builtin_shaders/part30/mesa_cache.db
  4358887      4 -rw-r--r--   1 lemonade lemonade       20 Apr 26 04:00 /var/lib/lemonade/.cache/radv_builtin_shaders/part30/mesa_cache.idx
  4358891      4 drwxr-xr-x   2 lemonade lemonade     4096 Apr 26 04:00 /var/lib/lemonade/.cache/radv_builtin_shaders/part32
  4358892      4 -rw-r--r--   1 lemonade lemonade       20 Apr 26 04:00 /var/lib/lemonade/.cache/radv_builtin_shaders/part32/mesa_cache.db
  4358893      4 -rw-r--r--   1 lemonade lemonade       20 Apr 26 04:00 /var/lib/lemonade/.cache/radv_builtin_shaders/part32/mesa_cache.idx
  4096754      4 drwxr-xr-x   2 lemonade lemonade     4096 Apr 26 04:00 /var/lib/lemonade/.cache/radv_builtin_shaders/part3
  4096755      4 -rw-r--r--   1 lemonade lemonade       20 Apr 26 04:00 /var/lib/lemonade/.cache/radv_builtin_shaders/part3/mesa_cache.db
  4096756      4 -rw-r--r--   1 lemonade lemonade       20 Apr 26 04:00 5 05:54 /var/lib/lemonade/.cache/comgr
  4084137     44 -rw-------   1 lemonade lemonade    44728 Apr 25 05:53 /var/lib/lemonade/.cache/comgr/llvmcache-276bf1d80f356c684404879ad84a02ead16ad03c07013d011c2f08b8735721a4
  4084140   3664 -rw-------   1 lemonade lemonade  3749312 Apr 25 05:54 /var/lib/lemonade/.cache/comgr/llvmcache-13d80f621f0eb41aeb7b48533349174ceb0f8beeb72fba1f64e06502f84a1a39
  4084135      0 -rw-r--r--   1 lemonade lemonade        0 Apr 26 04:44 /var/lib/lemonade/.cache/comgr/llvmcache.timestamp
  4084136     44 -rw-------   1 lemonade lemonade    42088 Apr 25 05:53 /var/lib/lemonade/.cache/comgr/llvmcache-1a6f71eb06f95c03470266230f32bfa1f72143c8b6637e643721d83296a09a0f
  4084138   4276 -rw-------   1 lemonade lemonade  4378008 Apr 25 05:53 /var/lib/lemonade/.cache/comgr/llvmcache-4d325caeada6932038da88d50caca1ed6ba2a5fd7bf5f06d83f85c12b1712e33
  4084134     40 -rw-------   1 lemonade lemonade    39660 Apr 25 05:53 /var/lib/lemonade/.cache/comgr/llvmcache-15eb7b1b9ac359c975b4cee13498995da948b75bfc06ad1d6866acc977c476e7
  4084139     16 -rw-------   1 lemonade lemonade    14904 Apr 25 05:53 /var/lib/lemonade/.cache/comgr/llvmcache-c5efd438eb2ac834ea736c36215da17ea15748e39dea02128b0db3c9ced3137a
  3285123      4 drwxr-xr-x   3 lemonade lemonade     4096 Apr 26 03:56 /var/lib/lemonade/.cache/lemonade
  3277254      4 -rw-r--r--   1 lemonade lemonade      252 Apr 26 04:44 /var/lib/lemonade/.cache/lemonade/recipe_options.json
  4081657      4 drwxr-xr-x   6 lemonade lemonade     4096 Apr 26 14:11 /var/lib/lemonade/.cache/lemonade/bin
  4081678      4 drwxr-xr-x   4 lemonade lemonade     4096 Apr 25 05:48 /var/lib/lemonade/.cache/lemonade/bin/llamacpp
  4083714      4 drwxr-xr-x   3 lemonade lemonade     4096 Apr 25 05:38 /var/lib/lemonade/.cache/lemonade/bin/whispercpp
  4081804      4 drwxr-xr-x   3 lemonade lemonade     4096 Apr 26 14:11 /var/lib/lemonade/.cache/lemonade/bin/kokoro
  4081732      4 drwxr-xr-x   3 lemonade lemonade     4096 Apr 25 05:27 /var/lib/lemonade/.cache/lemonade/bin/sd-cpp
  3276989      4 -rw-r--r--   1 lemonade lemonade      988 Apr 26 03:48 /var/lib/lemonade/.cache/lemonade/config.json
  4083697      4 drwxr-xr-x   3 lemonade lemonade     4096 Apr 25 05:27 /var/lib/lemonade/.cache/huggingface
  4083698      4 drwxr-xr-x   7 lemonade lemonade     4096 Apr 26 14:11 /var/lib/lemonade/.cache/huggingface/hub
  4083704      4 drwxr-xr-x   4 lemonade lemonade     4096 Apr 25 05:27 /var/lib/lemonade/.cache/huggingface/hub/models--Comfy-Org--vae-text-encorder-for-flux-klein-9b
  4083709      4 drwxr-xr-x   4 lemonade lemonade     4096 Apr 25 05:27 /var/lib/lemonade/.cache/huggingface/hub/models--unsloth--Qwen3-8B-GGUF
  4083745      4 drwxr-xr-x   4 lemonade lemonade     4096 Apr 25 05:38 /var/lib/lemonade/.cache/huggingface/hub/models--ggerganov--whisper.cpp
  4083699      4 drwxr-xr-x   4 lemonade lemonade     4096 Apr 25 05:27 /var/lib/lemonade/.cache/huggingface/hub/models--unsloth--FLUX.2-klein-9B-GGUF
  4227848      4 drwxr-xr-x   4 lemonade lemonade     4096 Apr 26 14:11 /var/lib/lemonade/.cache/huggingface/hub/models--mikkoph--kokoro-onnx

===== 6. Are server_models.json and user_models.json separate files? =====

/var/lib/lemonade/.cache/lemonade/server_models.json — not found

/var/lib/lemonade/.cache/lemonade/user_models.json — not found


===== 7. FastFlowLM default model cache path =====

/home/vir/.config/flm — not found
/home/vir/.cache/flm — not found
/home/vir/.local/share/flm — not found

FLM_MODEL_PATH env var: (not set)

===== 8. Full contents of /opt/fastflowlm/ =====

/opt/fastflowlm/:
total 20
drwxr-xr-x 5 root root 4096 Apr 25 05:42 .
drwxr-xr-x 6 root root 4096 Apr 25 16:30 ..
drwxr-xr-x 2 root root 4096 Apr 25 05:42 bin
drwxr-xr-x 3 root root 4096 Apr 25 05:42 lib
drwxr-xr-x 3 root root 4096 Apr 25 05:42 share

/opt/fastflowlm/bin:
total 79980
drwxr-xr-x 2 root root     4096 Apr 25 05:42 .
drwxr-xr-x 5 root root     4096 Apr 25 05:42 ..
-rwxr-xr-x 1 root root 81889368 Apr 15 12:07 flm

/opt/fastflowlm/lib:
total 35492
drwxr-xr-x 3 root root    4096 Apr 25 05:42 .
drwxr-xr-x 5 root root    4096 Apr 25 05:42 ..
drwxr-xr-x 3 root root    4096 Apr 25 05:42 cmake
-rw-r--r-- 1 root root  117192 Apr 15 12:07 libdequant.so
-rw-r--r-- 1 root root  111344 Apr 15 12:07 libgemm.so
-rw-r--r-- 1 root root 2563184 Apr 15 12:07 libgemma4e_npu.so
-rw-r--r-- 1 root root 2044992 Apr 15 12:07 libgemma_embedding.so
-rw-r--r-- 1 root root 2279632 Apr 15 12:07 libgemma_npu.so
-rw-r--r-- 1 root root 2186056 Apr 15 12:07 libgemma_text_npu.so
-rw-r--r-- 1 root root 2153760 Apr 15 12:07 libgpt_oss_npu.so
-rw-r--r-- 1 root root 2012496 Apr 15 12:07 liblfm2_npu.so
-rw-r--r-- 1 root root 1991616 Apr 15 12:07 libllama_npu.so
-rw-r--r-- 1 root root 1903928 Apr 15 12:07 liblm_head.so
-rw-r--r-- 1 root root   99600 Apr 15 12:07 libmha.so
-rw-r--r-- 1 root root 1987728 Apr 15 12:07 libnanbeige_npu.so
-rw-r--r-- 1 root root 1987728 Apr 15 12:07 libphi4_npu.so
-rw-r--r-- 1 root root 1637816 Apr 15 12:07 libq4_npu_eXpress.so
-rw-r--r-- 1 root root 2094240 Apr 15 12:07 libqwen2_npu.so
-rw-r--r-- 1 root root 2226712 Apr 15 12:07 libqwen2vl_npu.so
-rw-r--r-- 1 root root 2374400 Apr 15 12:07 libqwen3_5vl_npu.so
-rw-r--r-- 1 root root 2092080 Apr 15 12:07 libqwen3_npu.so
-rw-r--r-- 1 root root 2262248 Apr 15 12:07 libqwen3vl_npu.so
-rw-r--r-- 1 root root 2165088 Apr 15 12:07 libwhisper_npu.so

/opt/fastflowlm/lib/cmake:
total 12
drwxr-xr-x 3 root root 4096 Apr 25 05:42 .
drwxr-xr-x 3 root root 4096 Apr 25 05:42 ..
drwxr-xr-x 2 root root 4096 Apr 25 05:42 msgpack-cxx

/opt/fastflowlm/lib/cmake/msgpack-cxx:
total 24
drwxr-xr-x 2 root root 4096 Apr 25 05:42 .
drwxr-xr-x 3 root root 4096 Apr 25 05:42 ..
-rw-r--r-- 1 root root 2303 Apr 15 12:07 msgpack-cxx-config-version.cmake
-rw-r--r-- 1 root root 1079 Apr 15 12:07 msgpack-cxx-config.cmake
-rw-r--r-- 1 root root 4219 Apr 15 12:07 msgpack-cxx-targets.cmake

/opt/fastflowlm/share:
total 12
drwxr-xr-x 3 root root 4096 Apr 25 05:42 .
drwxr-xr-x 5 root root 4096 Apr 25 05:42 ..
drwxr-xr-x 3 root root 4096 Apr 25 05:42 flm

/opt/fastflowlm/share/flm:
total 52
drwxr-xr-x  3 root root  4096 Apr 25 05:42 .
drwxr-xr-x  3 root root  4096 Apr 25 05:42 ..
-rw-r--r--  1 root root 39455 Apr 15 12:07 model_list.json
drwxr-xr-x 41 root root  4096 Apr 25 05:42 xclbins

/opt/fastflowlm/share/flm/xclbins:
total 164
drwxr-xr-x 41 root root 4096 Apr 25 05:42 .
drwxr-xr-x  3 root root 4096 Apr 25 05:42 ..
drwxr-xr-x  2 root root 4096 Apr 25 05:42 DeepSeek-R1-0528-Qwen3-8B-NPU2
drwxr-xr-x  2 root root 4096 Apr 25 05:42 Deepseek-R1-Distill-Llama-8B-NPU2
drwxr-xr-x  2 root root 4096 Apr 25 05:42 Embedding-Gemma-300M-NPU2
drwxr-xr-x  2 root root 4096 Apr 25 05:42 GPT-OSS-20B-NPU2
drwxr-xr-x  2 root root 4096 Apr 25 05:42 GPT-OSS-Safeguard-20b-NPU2
drwxr-xr-x  2 root root 4096 Apr 25 05:42 Gemma3-1B-NPU2
drwxr-xr-x  2 root root 4096 Apr 25 05:42 Gemma3-270M-NPU2
drwxr-xr-x  2 root root 4096 Apr 25 05:42 Gemma3-4B-NPU2
drwxr-xr-x  2 root root 4096 Apr 25 05:42 Gemma4-E2B-IT-NPU2
drwxr-xr-x  2 root root 4096 Apr 25 05:42 LFM2-1.2B-NPU2
drwxr-xr-x  2 root root 4096 Apr 25 05:42 LFM2-1.2B-Tool-NPU2
drwxr-xr-x  2 root root 4096 Apr 25 05:42 LFM2-2.6B-NPU2
drwxr-xr-x  2 root root 4096 Apr 25 05:42 LFM2-2.6B-Transcript-NPU2
drwxr-xr-x  2 root root 4096 Apr 25 05:42 LFM2.5-1.2B-NPU2
drwxr-xr-x  2 root root 4096 Apr 25 05:42 LFM2.5-1.2B-Thinking-NPU2
drwxr-xr-x  2 root root 4096 Apr 25 05:42 Llama-3.1-8B-NPU2
drwxr-xr-x  2 root root 4096 Apr 25 05:42 Llama-3.2-1B-NPU2
drwxr-xr-x  2 root root 4096 Apr 25 05:42 Llama-3.2-3B-NPU2
drwxr-xr-x  2 root root 4096 Apr 25 05:42 Llama-xLAM-2-8B-fc-r-NPU2
drwxr-xr-x  2 root root 4096 Apr 25 05:42 Medgemma-1.5-4B-NPU2
drwxr-xr-x  2 root root 4096 Apr 25 05:42 Medgemma-4B-NPU2
drwxr-xr-x  2 root root 4096 Apr 25 05:42 Nanbeige4.1-3B-NPU2
drwxr-xr-x  2 root root 4096 Apr 25 05:42 Phi4-mini-Instruct-NPU2
drwxr-xr-x  2 root root 4096 Apr 25 05:42 Qwen2.5-3B-Instruct-NPU2
drwxr-xr-x  2 root root 4096 Apr 25 05:42 Qwen2.5-VL-3B-Instruct-NPU2
drwxr-xr-x  2 root root 4096 Apr 25 05:42 Qwen3-0.6B-NPU2
drwxr-xr-x  2 root root 4096 Apr 25 05:42 Qwen3-1.7B-NPU2
drwxr-xr-x  2 root root 4096 Apr 25 05:42 Qwen3-4B-Instruct-2507-NPU2
drwxr-xr-x  2 root root 4096 Apr 25 05:42 Qwen3-4B-NPU2
drwxr-xr-x  2 root root 4096 Apr 25 05:42 Qwen3-4B-Thinking-2507-NPU2
drwxr-xr-x  2 root root 4096 Apr 25 05:42 Qwen3-8B-NPU2
drwxr-xr-x  2 root root 4096 Apr 25 05:42 Qwen3-VL-4B-Instruct-NPU2
drwxr-xr-x  2 root root 4096 Apr 25 05:42 Qwen3-VL-4B-Thinking-NPU2
drwxr-xr-x  2 root root 4096 Apr 25 05:42 Qwen3.5-0.8B-NPU2
drwxr-xr-x  2 root root 4096 Apr 25 05:42 Qwen3.5-2B-NPU2
drwxr-xr-x  2 root root 4096 Apr 25 05:42 Qwen3.5-4B-NPU2
drwxr-xr-x  2 root root 4096 Apr 25 05:42 Qwen3.5-9B-NPU2
drwxr-xr-x  2 root root 4096 Apr 25 05:42 Translategemma-4B-Instruct-NPU2
drwxr-xr-x  2 root root 4096 Apr 25 05:42 Whisper-V3-Turbo-NPU2

/opt/fastflowlm/share/flm/xclbins/DeepSeek-R1-0528-Qwen3-8B-NPU2:
total 1368
drwxr-xr-x  2 root root   4096 Apr 25 05:42 .
drwxr-xr-x 41 root root   4096 Apr 25 05:42 ..
-rw-r--r--  1 root root 316923 Apr 15 12:07 attn.xclbin
-rw-r--r--  1 root root 114059 Apr 15 12:07 dequant.xclbin
-rw-r--r--  1 root root 449163 Apr 15 12:07 layer.xclbin
-rw-r--r--  1 root root 507419 Apr 15 12:07 mm.xclbin

/opt/fastflowlm/share/flm/xclbins/Deepseek-R1-Distill-Llama-8B-NPU2:
total 1364
drwxr-xr-x  2 root root   4096 Apr 25 05:42 .
drwxr-xr-x 41 root root   4096 Apr 25 05:42 ..
-rw-r--r--  1 root root 316923 Apr 15 12:07 attn.xclbin
-rw-r--r--  1 root root 114059 Apr 15 12:07 dequant.xclbin
-rw-r--r--  1 root root 445275 Apr 15 12:07 layer.xclbin
-rw-r--r--  1 root root 507419 Apr 15 12:07 mm.xclbin

/opt/fastflowlm/share/flm/xclbins/Embedding-Gemma-300M-NPU2:
total 840
drwxr-xr-x  2 root root   4096 Apr 25 05:42 .
drwxr-xr-x 41 root root   4096 Apr 25 05:42 ..
-rw-r--r--  1 root root 274427 Apr 15 12:07 attn_full_mask.xclbin
-rw-r--r--  1 root root 175499 Apr 15 12:07 mm.xclbin
-rw-r--r--  1 root root 129627 Apr 15 12:07 mv.xclbin
-rw-r--r--  1 root root 269307 Apr 15 12:07 sliding_attn.xclbin

/opt/fastflowlm/share/flm/xclbins/GPT-OSS-20B-NPU2:
total 2436
drwxr-xr-x  2 root root   4096 Apr 25 05:42 .
drwxr-xr-x 41 root root   4096 Apr 25 05:42 ..
-rw-r--r--  1 root root 320443 Apr 15 12:07 attn.xclbin
-rw-r--r--  1 root root 319339 Apr 15 12:07 dequant.xclbin
-rw-r--r--  1 root root 146027 Apr 15 12:07 expert.xclbin
-rw-r--r--  1 root root 562427 Apr 15 12:07 layer.xclbin
-rw-r--r--  1 root root 580315 Apr 15 12:07 mm.xclbin
-rw-r--r--  1 root root 547547 Apr 15 12:07 short_seq_mm.xclbin

/opt/fastflowlm/share/flm/xclbins/GPT-OSS-Safeguard-20b-NPU2:
total 2436
drwxr-xr-x  2 root root   4096 Apr 25 05:42 .
drwxr-xr-x 41 root root   4096 Apr 25 05:42 ..
-rw-r--r--  1 root root 320443 Apr 15 12:07 attn.xclbin
-rw-r--r--  1 root root 319339 Apr 15 12:07 dequant.xclbin
-rw-r--r--  1 root root 146027 Apr 15 12:07 expert.xclbin
-rw-r--r--  1 root root 562427 Apr 15 12:07 layer.xclbin
-rw-r--r--  1 root root 580315 Apr 15 12:07 mm.xclbin
-rw-r--r--  1 root root 547547 Apr 15 12:07 short_seq_mm.xclbin

/opt/fastflowlm/share/flm/xclbins/Gemma3-1B-NPU2:
total 1108
drwxr-xr-x  2 root root   4096 Apr 25 05:42 .
drwxr-xr-x 41 root root   4096 Apr 25 05:42 ..
-rw-r--r--  1 root root 316923 Apr 15 12:07 attn.xclbin
-rw-r--r--  1 root root 103915 Apr 15 12:07 dequant.xclbin
-rw-r--r--  1 root root 244363 Apr 15 12:07 layer.xclbin
-rw-r--r--  1 root root 230667 Apr 15 12:07 lm_head.xclbin
-rw-r--r--  1 root root 218699 Apr 15 12:07 mm.xclbin

/opt/fastflowlm/share/flm/xclbins/Gemma3-270M-NPU2:
total 1084
drwxr-xr-x  2 root root   4096 Apr 25 05:42 .
drwxr-xr-x 41 root root   4096 Apr 25 05:42 ..
-rw-r--r--  1 root root 316923 Apr 15 12:07 attn.xclbin
-rw-r--r--  1 root root 103915 Apr 15 12:07 dequant.xclbin
-rw-r--r--  1 root root 218763 Apr 15 12:07 layer.xclbin
-rw-r--r--  1 root root 230667 Apr 15 12:07 lm_head.xclbin
-rw-r--r--  1 root root 218699 Apr 15 12:07 mm.xclbin

/opt/fastflowlm/share/flm/xclbins/Gemma3-4B-NPU2:
total 2732
drwxr-xr-x  2 root root   4096 Apr 25 05:42 .
drwxr-xr-x 41 root root   4096 Apr 25 05:42 ..
-rw-r--r--  1 root root 317147 Apr 15 12:07 attn.xclbin
-rw-r--r--  1 root root 114059 Apr 15 12:07 dequant.xclbin
-rw-r--r--  1 root root 386123 Apr 15 12:07 layer.xclbin
-rw-r--r--  1 root root 352011 Apr 15 12:07 lm_head.xclbin
-rw-r--r--  1 root root 507419 Apr 15 12:07 mm.xclbin
-rw-r--r--  1 root root 584588 Apr 15 12:07 vision_attn.xclbin
-rw-r--r--  1 root root 516123 Apr 15 12:07 vision_mm.xclbin

/opt/fastflowlm/share/flm/xclbins/Gemma4-E2B-IT-NPU2:
total 3672
drwxr-xr-x  2 root root   4096 Apr 25 05:42 .
drwxr-xr-x 41 root root   4096 Apr 25 05:42 ..
-rw-r--r--  1 root root 299003 Apr 15 12:07 attn.xclbin
-rw-r--r--  1 root root 311756 Apr 15 12:07 audio_conv1d.xclbin
-rw-r--r--  1 root root 114059 Apr 15 12:07 dequant.xclbin
-rw-r--r--  1 root root 305035 Apr 15 12:07 layer.xclbin
-rw-r--r--  1 root root 460299 Apr 15 12:07 lm_head.xclbin
-rw-r--r--  1 root root 507419 Apr 15 12:07 mm.xclbin
-rw-r--r--  1 root root 314875 Apr 15 12:07 swa.xclbin
-rw-r--r--  1 root root 584076 Apr 15 12:07 vision_attn.xclbin
-rw-r--r--  1 root root 520412 Apr 15 12:07 vision_mm.xclbin
-rw-r--r--  1 root root 316124 Apr 15 12:07 vision_mm_high_precision.xclbin

/opt/fastflowlm/share/flm/xclbins/LFM2-1.2B-NPU2:
total 1484
drwxr-xr-x  2 root root   4096 Apr 25 05:42 .
drwxr-xr-x 41 root root   4096 Apr 25 05:42 ..
-rw-r--r--  1 root root 407035 Apr 15 12:07 attn.xclbin
-rw-r--r--  1 root root 118475 Apr 15 12:07 conv.xclbin
-rw-r--r--  1 root root 112523 Apr 15 12:07 dequant.xclbin
-rw-r--r--  1 root root 357835 Apr 15 12:07 layer.xclbin
-rw-r--r--  1 root root 507419 Apr 15 12:07 mm.xclbin

/opt/fastflowlm/share/flm/xclbins/LFM2-1.2B-Tool-NPU2:
total 1484
drwxr-xr-x  2 root root   4096 Apr 25 05:42 .
drwxr-xr-x 41 root root   4096 Apr 25 05:42 ..
-rw-r--r--  1 root root 407035 Apr 15 12:07 attn.xclbin
-rw-r--r--  1 root root 118475 Apr 15 12:07 conv.xclbin
-rw-r--r--  1 root root 112523 Apr 15 12:07 dequant.xclbin
-rw-r--r--  1 root root 357835 Apr 15 12:07 layer.xclbin
-rw-r--r--  1 root root 507419 Apr 15 12:07 mm.xclbin

/opt/fastflowlm/share/flm/xclbins/LFM2-2.6B-NPU2:
total 1484
drwxr-xr-x  2 root root   4096 Apr 25 05:42 .
drwxr-xr-x 41 root root   4096 Apr 25 05:42 ..
-rw-r--r--  1 root root 407035 Apr 15 12:07 attn.xclbin
-rw-r--r--  1 root root 118475 Apr 15 12:07 conv.xclbin
-rw-r--r--  1 root root 112523 Apr 15 12:07 dequant.xclbin
-rw-r--r--  1 root root 357835 Apr 15 12:07 layer.xclbin
-rw-r--r--  1 root root 507419 Apr 15 12:07 mm.xclbin

/opt/fastflowlm/share/flm/xclbins/LFM2-2.6B-Transcript-NPU2:
total 1484
drwxr-xr-x  2 root root   4096 Apr 25 05:42 .
drwxr-xr-x 41 root root   4096 Apr 25 05:42 ..
-rw-r--r--  1 root root 407035 Apr 15 12:07 attn.xclbin
-rw-r--r--  1 root root 118475 Apr 15 12:07 conv.xclbin
-rw-r--r--  1 root root 112523 Apr 15 12:07 dequant.xclbin
-rw-r--r--  1 root root 357835 Apr 15 12:07 layer.xclbin
-rw-r--r--  1 root root 507419 Apr 15 12:07 mm.xclbin

/opt/fastflowlm/share/flm/xclbins/LFM2.5-1.2B-NPU2:
total 1484
drwxr-xr-x  2 root root   4096 Apr 25 05:42 .
drwxr-xr-x 41 root root   4096 Apr 25 05:42 ..
-rw-r--r--  1 root root 407035 Apr 15 12:07 attn.xclbin
-rw-r--r--  1 root root 118475 Apr 15 12:07 conv.xclbin
-rw-r--r--  1 root root 112523 Apr 15 12:07 dequant.xclbin
-rw-r--r--  1 root root 357835 Apr 15 12:07 layer.xclbin
-rw-r--r--  1 root root 507419 Apr 15 12:07 mm.xclbin

/opt/fastflowlm/share/flm/xclbins/LFM2.5-1.2B-Thinking-NPU2:
total 1544
drwxr-xr-x  2 root root   4096 Apr 25 05:42 .
drwxr-xr-x 41 root root   4096 Apr 25 05:42 ..
-rw-r--r--  1 root root 407035 Apr 15 12:07 attn.xclbin
-rw-r--r--  1 root root 118475 Apr 15 12:07 conv.xclbin
-rw-r--r--  1 root root 112523 Apr 15 12:07 dequant.xclbin
-rw-r--r--  1 root root 418507 Apr 15 12:07 layer.xclbin
-rw-r--r--  1 root root 507419 Apr 15 12:07 mm.xclbin

/opt/fastflowlm/share/flm/xclbins/Llama-3.1-8B-NPU2:
total 1364
drwxr-xr-x  2 root root   4096 Apr 25 05:42 .
drwxr-xr-x 41 root root   4096 Apr 25 05:42 ..
-rw-r--r--  1 root root 316923 Apr 15 12:07 attn.xclbin
-rw-r--r--  1 root root 114059 Apr 15 12:07 dequant.xclbin
-rw-r--r--  1 root root 445275 Apr 15 12:07 layer.xclbin
-rw-r--r--  1 root root 507419 Apr 15 12:07 mm.xclbin

/opt/fastflowlm/share/flm/xclbins/Llama-3.2-1B-NPU2:
total 2000
drwxr-xr-x  2 root root   4096 Apr 25 05:42 .
drwxr-xr-x 41 root root   4096 Apr 25 05:42 ..
-rw-r--r--  1 root root 407035 Apr 15 12:07 attn.xclbin
-rw-r--r--  1 root root 114059 Apr 15 12:07 dequant.xclbin
-rw-r--r--  1 root root 421243 Apr 15 12:07 layer.xclbin
-rw-r--r--  1 root root 584411 Apr 15 12:07 mm.xclbin
-rw-r--r--  1 root root 507419 Apr 15 12:07 mm_old.xclbin

/opt/fastflowlm/share/flm/xclbins/Llama-3.2-3B-NPU2:
total 1364
drwxr-xr-x  2 root root   4096 Apr 25 05:42 .
drwxr-xr-x 41 root root   4096 Apr 25 05:42 ..
-rw-r--r--  1 root root 317659 Apr 15 12:07 attn.xclbin
-rw-r--r--  1 root root 114059 Apr 15 12:07 dequant.xclbin
-rw-r--r--  1 root root 445627 Apr 15 12:07 layer.xclbin
-rw-r--r--  1 root root 507419 Apr 15 12:07 mm.xclbin

/opt/fastflowlm/share/flm/xclbins/Llama-xLAM-2-8B-fc-r-NPU2:
total 1628
drwxr-xr-x  2 root root   4096 Apr 25 05:42 .
drwxr-xr-x 41 root root   4096 Apr 25 05:42 ..
-rw-r--r--  1 root root 698331 Apr 15 12:07 attn.xclbin
-rw-r--r--  1 root root 115691 Apr 15 12:07 dequant.xclbin
-rw-r--r--  1 root root 331851 Apr 15 12:07 layer.xclbin
-rw-r--r--  1 root root 152843 Apr 15 12:07 lm_head.xclbin
-rw-r--r--  1 root root 347675 Apr 15 12:07 mm.xclbin

/opt/fastflowlm/share/flm/xclbins/Medgemma-1.5-4B-NPU2:
total 2700
drwxr-xr-x  2 root root   4096 Apr 25 05:42 .
drwxr-xr-x 41 root root   4096 Apr 25 05:42 ..
-rw-r--r--  1 root root 317147 Apr 15 12:07 attn.xclbin
-rw-r--r--  1 root root 114059 Apr 15 12:07 dequant.xclbin
-rw-r--r--  1 root root 386123 Apr 15 12:07 layer.xclbin
-rw-r--r--  1 root root 352011 Apr 15 12:07 lm_head.xclbin
-rw-r--r--  1 root root 507419 Apr 15 12:07 mm.xclbin
-rw-r--r--  1 root root 549259 Apr 15 12:07 vision_attn.xclbin
-rw-r--r--  1 root root 516123 Apr 15 12:07 vision_mm.xclbin

/opt/fastflowlm/share/flm/xclbins/Medgemma-4B-NPU2:
total 2700
drwxr-xr-x  2 root root   4096 Apr 25 05:42 .
drwxr-xr-x 41 root root   4096 Apr 25 05:42 ..
-rw-r--r--  1 root root 317147 Apr 15 12:07 attn.xclbin
-rw-r--r--  1 root root 114059 Apr 15 12:07 dequant.xclbin
-rw-r--r--  1 root root 386123 Apr 15 12:07 layer.xclbin
-rw-r--r--  1 root root 352011 Apr 15 12:07 lm_head.xclbin
-rw-r--r--  1 root root 507419 Apr 15 12:07 mm.xclbin
-rw-r--r--  1 root root 549259 Apr 15 12:07 vision_attn.xclbin
-rw-r--r--  1 root root 516123 Apr 15 12:07 vision_mm.xclbin

/opt/fastflowlm/share/flm/xclbins/Nanbeige4.1-3B-NPU2:
total 1256
drwxr-xr-x  2 root root   4096 Apr 25 05:42 .
drwxr-xr-x 41 root root   4096 Apr 25 05:42 ..
-rw-r--r--  1 root root 316923 Apr 15 12:07 attn.xclbin
-rw-r--r--  1 root root 114059 Apr 15 12:07 dequant.xclbin
-rw-r--r--  1 root root 332987 Apr 15 12:07 layer.xclbin
-rw-r--r--  1 root root 507419 Apr 15 12:07 mm.xclbin

/opt/fastflowlm/share/flm/xclbins/Phi4-mini-Instruct-NPU2:
total 1352
drwxr-xr-x  2 root root   4096 Apr 25 05:42 .
drwxr-xr-x 41 root root   4096 Apr 25 05:42 ..
-rw-r--r--  1 root root 317659 Apr 15 12:07 attn.xclbin
-rw-r--r--  1 root root 114059 Apr 15 12:07 dequant.xclbin
-rw-r--r--  1 root root 433995 Apr 15 12:07 layer.xclbin
-rw-r--r--  1 root root 507419 Apr 15 12:07 mm.xclbin

/opt/fastflowlm/share/flm/xclbins/Qwen2.5-3B-Instruct-NPU2:
total 1144
drwxr-xr-x  2 root root   4096 Apr 25 05:42 .
drwxr-xr-x 41 root root   4096 Apr 25 05:42 ..
-rw-r--r--  1 root root 316923 Apr 15 12:07 attn.xclbin
-rw-r--r--  1 root root 112523 Apr 15 12:07 dequant.xclbin
-rw-r--r--  1 root root 217627 Apr 15 12:07 layer.xclbin
-rw-r--r--  1 root root 507419 Apr 15 12:07 mm.xclbin

/opt/fastflowlm/share/flm/xclbins/Qwen2.5-VL-3B-Instruct-NPU2:
total 2832
drwxr-xr-x  2 root root   4096 Apr 25 05:42 .
drwxr-xr-x 41 root root   4096 Apr 25 05:42 ..
-rw-r--r--  1 root root 316923 Apr 15 12:07 attn.xclbin
-rw-r--r--  1 root root 114059 Apr 15 12:07 dequant.xclbin
-rw-r--r--  1 root root 365339 Apr 15 12:07 layer.xclbin
-rw-r--r--  1 root root 507419 Apr 15 12:07 mm.xclbin
-rw-r--r--  1 root root 584588 Apr 15 12:07 vision_attention.xclbin
-rw-r--r--  1 root root 518363 Apr 15 12:07 vision_mm.xclbin
-rw-r--r--  1 root root 473932 Apr 15 12:07 vision_window_attention.xclbin

/opt/fastflowlm/share/flm/xclbins/Qwen3-0.6B-NPU2:
total 1368
drwxr-xr-x  2 root root   4096 Apr 25 05:42 .
drwxr-xr-x 41 root root   4096 Apr 25 05:42 ..
-rw-r--r--  1 root root 317147 Apr 15 12:07 attn.xclbin
-rw-r--r--  1 root root 114059 Apr 15 12:07 dequant.xclbin
-rw-r--r--  1 root root 450395 Apr 15 12:07 layer.xclbin
-rw-r--r--  1 root root 507419 Apr 15 12:07 mm.xclbin

/opt/fastflowlm/share/flm/xclbins/Qwen3-1.7B-NPU2:
total 1368
drwxr-xr-x  2 root root   4096 Apr 25 05:42 .
drwxr-xr-x 41 root root   4096 Apr 25 05:42 ..
-rw-r--r--  1 root root 317147 Apr 15 12:07 attn.xclbin
-rw-r--r--  1 root root 114059 Apr 15 12:07 dequant.xclbin
-rw-r--r--  1 root root 449627 Apr 15 12:07 layer.xclbin
-rw-r--r--  1 root root 507419 Apr 15 12:07 mm.xclbin

/opt/fastflowlm/share/flm/xclbins/Qwen3-4B-Instruct-2507-NPU2:
total 1368
drwxr-xr-x  2 root root   4096 Apr 25 05:42 .
drwxr-xr-x 41 root root   4096 Apr 25 05:42 ..
-rw-r--r--  1 root root 316923 Apr 15 12:07 attn.xclbin
-rw-r--r--  1 root root 114059 Apr 15 12:07 dequant.xclbin
-rw-r--r--  1 root root 449931 Apr 15 12:07 layer.xclbin
-rw-r--r--  1 root root 507419 Apr 15 12:07 mm.xclbin

/opt/fastflowlm/share/flm/xclbins/Qwen3-4B-NPU2:
total 1400
drwxr-xr-x  2 root root   4096 Apr 25 05:42 .
drwxr-xr-x 41 root root   4096 Apr 25 05:42 ..
-rw-r--r--  1 root root 316923 Apr 15 12:07 attn.xclbin
-rw-r--r--  1 root root 144779 Apr 15 12:07 dequant.xclbin
-rw-r--r--  1 root root 449931 Apr 15 12:07 layer.xclbin
-rw-r--r--  1 root root 507419 Apr 15 12:07 mm.xclbin

/opt/fastflowlm/share/flm/xclbins/Qwen3-4B-Thinking-2507-NPU2:
total 1368
drwxr-xr-x  2 root root   4096 Apr 25 05:42 .
drwxr-xr-x 41 root root   4096 Apr 25 05:42 ..
-rw-r--r--  1 root root 316923 Apr 15 12:07 attn.xclbin
-rw-r--r--  1 root root 114059 Apr 15 12:07 dequant.xclbin
-rw-r--r--  1 root root 449931 Apr 15 12:07 layer.xclbin
-rw-r--r--  1 root root 507419 Apr 15 12:07 mm.xclbin

/opt/fastflowlm/share/flm/xclbins/Qwen3-8B-NPU2:
total 1360
drwxr-xr-x  2 root root   4096 Apr 25 05:42 .
drwxr-xr-x 41 root root   4096 Apr 25 05:42 ..
-rw-r--r--  1 root root 316923 Apr 15 12:07 attn.xclbin
-rw-r--r--  1 root root 114059 Apr 15 12:07 dequant.xclbin
-rw-r--r--  1 root root 438859 Apr 15 12:07 layer.xclbin
-rw-r--r--  1 root root 507419 Apr 15 12:07 mm.xclbin

/opt/fastflowlm/share/flm/xclbins/Qwen3-VL-4B-Instruct-NPU2:
total 2416
drwxr-xr-x  2 root root   4096 Apr 25 05:42 .
drwxr-xr-x 41 root root   4096 Apr 25 05:42 ..
-rw-r--r--  1 root root 316923 Apr 15 12:07 attn.xclbin
-rw-r--r--  1 root root 114059 Apr 15 12:07 dequant.xclbin
-rw-r--r--  1 root root 449931 Apr 15 12:07 layer.xclbin
-rw-r--r--  1 root root 507419 Apr 15 12:07 mm.xclbin
-rw-r--r--  1 root root 583564 Apr 15 12:07 vision_attn.xclbin
-rw-r--r--  1 root root 486939 Apr 15 12:07 vision_mm.xclbin

/opt/fastflowlm/share/flm/xclbins/Qwen3-VL-4B-Thinking-NPU2:
total 2312
drwxr-xr-x  2 root root   4096 Apr 25 05:42 .
drwxr-xr-x 41 root root   4096 Apr 25 05:42 ..
-rw-r--r--  1 root root 698331 Apr 15 12:07 attn.xclbin
-rw-r--r--  1 root root 115179 Apr 15 12:07 dequant.xclbin
-rw-r--r--  1 root root 302379 Apr 15 12:07 layer.xclbin
-rw-r--r--  1 root root 153355 Apr 15 12:07 lm_head.xclbin
-rw-r--r--  1 root root 347675 Apr 15 12:07 mm.xclbin
-rw-r--r--  1 root root 242043 Apr 15 12:07 vision_attn.xclbin
-rw-r--r--  1 root root 486939 Apr 15 12:07 vision_mm.xclbin

/opt/fastflowlm/share/flm/xclbins/Qwen3.5-0.8B-NPU2:
total 3248
drwxr-xr-x  2 root root   4096 Apr 25 05:42 .
drwxr-xr-x 41 root root   4096 Apr 25 05:42 ..
-rw-r--r--  1 root root 199964 Apr 15 12:07 GateDeltaNet_prefill.xclbin
-rw-r--r--  1 root root 316923 Apr 15 12:07 attn.xclbin
-rw-r--r--  1 root root 386379 Apr 15 12:07 conv.xclbin
-rw-r--r--  1 root root 144779 Apr 15 12:07 dequant.xclbin
-rw-r--r--  1 root root 358491 Apr 15 12:07 layer.xclbin
-rw-r--r--  1 root root 284171 Apr 15 12:07 lm_head.xclbin
-rw-r--r--  1 root root 507419 Apr 15 12:07 mm.xclbin
-rw-r--r--  1 root root 583564 Apr 15 12:07 vision_attn.xclbin
-rw-r--r--  1 root root 516123 Apr 15 12:07 vision_mm.xclbin

/opt/fastflowlm/share/flm/xclbins/Qwen3.5-2B-NPU2:
total 3204
drwxr-xr-x  2 root root   4096 Apr 25 05:42 .
drwxr-xr-x 41 root root   4096 Apr 25 05:42 ..
-rw-r--r--  1 root root 199964 Apr 15 12:07 GateDeltaNet_prefill.xclbin
-rw-r--r--  1 root root 316923 Apr 15 12:07 attn.xclbin
-rw-r--r--  1 root root 386379 Apr 15 12:07 conv.xclbin
-rw-r--r--  1 root root 144779 Apr 15 12:07 dequant.xclbin
-rw-r--r--  1 root root 358699 Apr 15 12:07 layer.xclbin
-rw-r--r--  1 root root 273931 Apr 15 12:07 lm_head.xclbin
-rw-r--r--  1 root root 507419 Apr 15 12:07 mm.xclbin
-rw-r--r--  1 root root 583564 Apr 15 12:07 vision_attn.xclbin
-rw-r--r--  1 root root 486939 Apr 15 12:07 vision_mm.xclbin

/opt/fastflowlm/share/flm/xclbins/Qwen3.5-4B-NPU2:
total 3240
drwxr-xr-x  2 root root   4096 Apr 25 05:42 .
drwxr-xr-x 41 root root   4096 Apr 25 05:42 ..
-rw-r--r--  1 root root 199964 Apr 15 12:07 GateDeltaNet_prefill.xclbin
-rw-r--r--  1 root root 316923 Apr 15 12:07 attn.xclbin
-rw-r--r--  1 root root 386379 Apr 15 12:07 conv.xclbin
-rw-r--r--  1 root root 144779 Apr 15 12:07 dequant.xclbin
-rw-r--r--  1 root root 396043 Apr 15 12:07 layer.xclbin
-rw-r--r--  1 root root 273931 Apr 15 12:07 lm_head.xclbin
-rw-r--r--  1 root root 507419 Apr 15 12:07 mm.xclbin
-rw-r--r--  1 root root 583564 Apr 15 12:07 vision_attn.xclbin
-rw-r--r--  1 root root 486939 Apr 15 12:07 vision_mm.xclbin

/opt/fastflowlm/share/flm/xclbins/Qwen3.5-9B-NPU2:
total 3276
drwxr-xr-x  2 root root   4096 Apr 25 05:42 .
drwxr-xr-x 41 root root   4096 Apr 25 05:42 ..
-rw-r--r--  1 root root 199964 Apr 15 12:07 GateDeltaNet_prefill.xclbin
-rw-r--r--  1 root root 316923 Apr 15 12:07 attn.xclbin
-rw-r--r--  1 root root 386379 Apr 15 12:07 conv.xclbin
-rw-r--r--  1 root root 144779 Apr 15 12:07 dequant.xclbin
-rw-r--r--  1 root root 399563 Apr 15 12:07 layer.xclbin
-rw-r--r--  1 root root 273931 Apr 15 12:07 lm_head.xclbin
-rw-r--r--  1 root root 507419 Apr 15 12:07 mm.xclbin
-rw-r--r--  1 root root 584588 Apr 15 12:07 vision_attn.xclbin
-rw-r--r--  1 root root 516123 Apr 15 12:07 vision_mm.xclbin

/opt/fastflowlm/share/flm/xclbins/Translategemma-4B-Instruct-NPU2:
total 2700
drwxr-xr-x  2 root root   4096 Apr 25 05:42 .
drwxr-xr-x 41 root root   4096 Apr 25 05:42 ..
-rw-r--r--  1 root root 317147 Apr 15 12:07 attn.xclbin
-rw-r--r--  1 root root 114059 Apr 15 12:07 dequant.xclbin
-rw-r--r--  1 root root 386123 Apr 15 12:07 layer.xclbin
-rw-r--r--  1 root root 352011 Apr 15 12:07 lm_head.xclbin
-rw-r--r--  1 root root 507419 Apr 15 12:07 mm.xclbin
-rw-r--r--  1 root root 549259 Apr 15 12:07 vision_attn.xclbin
-rw-r--r--  1 root root 516123 Apr 15 12:07 vision_mm.xclbin

/opt/fastflowlm/share/flm/xclbins/Whisper-V3-Turbo-NPU2:
total 1052
drwxr-xr-x  2 root root   4096 Apr 25 05:42 .
drwxr-xr-x 41 root root   4096 Apr 25 05:42 ..
-rw-r--r--  1 root root 137051 Apr 15 12:07 decoder_mv.xclbin
-rw-r--r--  1 root root 494315 Apr 15 12:07 encoder_attn.xclbin
-rw-r--r--  1 root root 114667 Apr 15 12:07 encoder_dequant.xclbin
-rw-r--r--  1 root root 163211 Apr 15 12:07 encoder_mm.xclbin
-rw-r--r--  1 root root 153355 Apr 15 12:07 whisper_head.xclbin

===== 9. What binary does /usr/bin/lemonade actually point to? =====

/usr/bin/lemonade: ELF 64-bit LSB pie executable, x86-64, version 1 (SYSV), dynamically linked, interpreter /lib64/ld-linux-x86-64.so.2, BuildID[sha1]=e92c7549309f6149a601abe603a8d3bef16e767e, for GNU/Linux 3.2.0, stripped
-rwxr-xr-x 1 root root 912016 Apr 16 16:47 /usr/bin/lemonade
/usr/bin/lemonade

===== 10. Lemonade package file list (dpkg) =====

/.
/etc
/etc/lemonade
/etc/lemonade/conf.d
/etc/lemonade/conf.d/zz-secrets.conf
/usr
/usr/bin
/usr/bin/lemonade
/usr/bin/lemonade-server
/usr/bin/lemond
/usr/lib
/usr/lib/systemd
/usr/lib/systemd/system
/usr/lib/systemd/system/lemonade-server.service
/usr/share
/usr/share/doc
/usr/share/doc/lemonade-server
/usr/share/doc/lemonade-server/README.Debian
/usr/share/doc/lemonade-server/changelog.Debian.gz
/usr/share/doc/lemonade-server/copyright
/usr/share/lemonade
/usr/share/lemonade/defaults.json
/usr/share/lemonade-server
/usr/share/lemonade-server/examples
/usr/share/lemonade-server/examples/README.md
/usr/share/lemonade-server/examples/api_image_edits.py
/usr/share/lemonade-server/examples/api_image_generation.py
/usr/share/lemonade-server/examples/api_image_variations.py
/usr/share/lemonade-server/examples/api_text_to_speech.py
/usr/share/lemonade-server/examples/debate-arena.md
/usr/share/lemonade-server/examples/llm-debate.html
/usr/share/lemonade-server/examples/migrate-to-systemd.sh
/usr/share/lemonade-server/examples/multi-model-tester.html
/usr/share/lemonade-server/examples/realtime_transcription.py
/usr/share/lemonade-server/resources
/usr/share/lemonade-server/resources/backend_versions.json
/usr/share/lemonade-server/resources/defaults.json
/usr/share/lemonade-server/resources/server_models.json
/usr/share/lemonade-server/resources/static
/usr/share/lemonade-server/resources/static/favicon.ico
/usr/share/lemonade-server/resources/static/index.html
/usr/share/lemonade-server/resources/web-app
/usr/share/lemonade-server/resources/web-app/ecd3a2194d527cfbf0bc.svg
/usr/share/lemonade-server/resources/web-app/favicon.ico
/usr/share/lemonade-server/resources/web-app/index.html
/usr/share/lemonade-server/resources/web-app/renderer.bundle.js
/usr/share/lemonade-server/resources/web-app/renderer.bundle.js.LICENSE.txt
/usr/share/man
/usr/share/man/man1
/usr/share/man/man1/lemonade-server.1.gz
/usr/share/man/man1/lemonade.1.gz
/usr/share/man/man1/lemond.1.gz
/usr/share/lemonade-server/resources/web-app/KaTeX_AMS-Regular.ttf
/usr/share/lemonade-server/resources/web-app/KaTeX_AMS-Regular.woff
/usr/share/lemonade-server/resources/web-app/KaTeX_AMS-Regular.woff2
/usr/share/lemonade-server/resources/web-app/KaTeX_Caligraphic-Bold.ttf
/usr/share/lemonade-server/resources/web-app/KaTeX_Caligraphic-Bold.woff
/usr/share/lemonade-server/resources/web-app/KaTeX_Caligraphic-Bold.woff2
/usr/share/lemonade-server/resources/web-app/KaTeX_Caligraphic-Regular.ttf
/usr/share/lemonade-server/resources/web-app/KaTeX_Caligraphic-Regular.woff

===== Done ====