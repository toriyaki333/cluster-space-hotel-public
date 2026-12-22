総点検: 止まりました System.ArgumentOutOfRangeException: Index was out of range. Must be non-negative and less than the size of the collection.
Parameter name: startIndex
  at System.BitConverter.ToInt32 (System.Byte[] value, System.Int32 startIndex) [0x00010] in <db9d86d68f4243139bf3b25ce22d9ff7>:0 
  at System.BitConverter.ToSingle (System.Byte[] value, System.Int32 startIndex) [0x00000] in <db9d86d68f4243139bf3b25ce22d9ff7>:0 
  at SpaceHotel.SpaceHotelInspect.F (System.Int32 ofs, System.Int32 i) [0x00000] in /work/.ci/project/Assets/SpaceHotel/Editor/SpaceHotelInspect.cs:43 
  at SpaceHotel.SpaceHotelInspect.DrawBoxes () [0x000a3] in /work/.ci/project/Assets/SpaceHotel/Editor/SpaceHotelInspect.cs:106 
  at SpaceHotel.SpaceHotelInspect.Run (System.Text.StringBuilder tm) [0x00136] in /work/.ci/project/Assets/SpaceHotel/Editor/SpaceHotelInspect.cs:75 
  at SpaceHotel.SpaceHotelInspect.RunCi () [0x0000c] in /work/.ci/project/Assets/SpaceHotel/Editor/SpaceHotelInspect.cs:54 